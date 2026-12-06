"""Gera o relatório final da IC no modelo de relatório final do PET-IEG.

O texto vem do relatório em LaTeX (`../relatorio_parcial/`), que continua sendo
a fonte única: este script lê as seções, as tabelas geradas, as figuras e a
bibliografia compilada (`main.bbl`) e preenche uma cópia do modelo oficial,
clonando os parágrafos-exemplo dele (o modelo não usa estilos nomeados; a
formatação está aplicada direto em cada parágrafo).

    python gerar_docx.py [--data DD/MM/AAAA] [--saida arquivo.docx]

O modelo fica em `modelo/` e não é versionado, porque traz nomes e e-mails de
terceiros (o exemplo do modelo é um relatório de minicurso).
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import re
import subprocess
from pathlib import Path

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from latex_pet import (
    Apendice,
    Bloco,
    Codigo,
    Contexto,
    Figura,
    Item,
    Paragrafo,
    Tabela,
    Titulo,
    Trecho,
    blocos,
    inline,
    ler_bbl,
)

AQUI = Path(__file__).resolve().parent
RELATORIO = AQUI.parent / "relatorio_parcial"
MODELO = AQUI / "modelo" / "modelo_relatorio_final.docx"
SAIDA = AQUI / "Relatorio_Final_PET_2026_RafaelNobre.docx"

TITULO = (
    "Comparação de Desempenho de Soluções de Bancos de Dados Vetoriais para Busca Semântica: "
    "uma análise entre pgvector e Bancos de Dados Especializados"
)
AUTORES = [("Rafael Nobre de Souza", "Bacharelado em Ciência da Computação/PET-IEG; rafael.ns@discente.ufopa.edu.br"),
           ("Celson Pantoja Lima", "IEG/UFOPA; celson.ufopa@gmail.com")]
FONTE = "Fonte: Autoria própria."
LARGURA_FIGURA = Cm(15.5)
# Código em linha um pouco menor que o texto, como o \small do relatório em LaTeX.
TAMANHO_CODIGO = Pt(10.5)
# Largura útil da página do modelo: A4 (21 cm) menos as margens laterais de 2,7 cm.
LARGURA_UTIL = Cm(15.6)

# Seções do modelo do PET e de onde vem o conteúdo de cada uma, no relatório
# em LaTeX. Modos: "arquivo" mantém a seção do LaTeX como subseção (níveis +1);
# "conteudo" descarta o título da seção do LaTeX e promove as subseções;
# "subsecao:<título>" pega só essa subseção; "sem:<título>" pega o arquivo sem ela.
SECOES_PET: list[tuple[str, list[tuple[str, str]]]] = [
    ("1. Descrição / Justificativa", [("02-introducao", "arquivo"), ("04-fundamentacao", "arquivo")]),
    ("2. Objetivos", [("03-objetivos", "conteudo")]),
    ("3. Desenvolvimento", [("08-cronograma", "arquivo"),
                            ("06-resultados", "subsecao:Configuração do ambiente experimental")]),
    ("4. Metodologia", [("05-metodologia", "conteudo")]),
    ("5. Resultados", [("06-resultados", "sem:Configuração do ambiente experimental")]),
    ("6. Considerações Finais", [("07-consideracoes", "conteudo")]),
]
APENDICES = "09-apendice"


# ---------------------------------------------------------------------------
# Leitura e seleção do conteúdo
# ---------------------------------------------------------------------------


def _ler_gerado(nome: str) -> str:
    return (RELATORIO / nome).read_text(encoding="utf-8")


def _blocos_de(arquivo: str) -> list[Bloco]:
    return blocos((RELATORIO / "secoes" / f"{arquivo}.tex").read_text(encoding="utf-8"), _ler_gerado)


def _selecionar(bs: list[Bloco], modo: str) -> list[Bloco]:
    """Aplica o modo da tabela SECOES_PET e devolve os blocos já com o nível final."""
    if modo == "arquivo":
        return [Titulo(b.nivel + 1, b.conteudo, b.rotulo) if isinstance(b, Titulo) else b for b in bs]
    corpo = [b for b in bs if not (isinstance(b, Titulo) and b.nivel == 1)]
    if modo == "conteudo":
        return corpo
    tipo, alvo = modo.split(":", 1)
    dentro, sel = False, []
    for b in corpo:
        if isinstance(b, Titulo) and b.nivel <= 2:
            dentro = b.nivel == 2 and b.conteudo == alvo
        if (tipo == "subsecao") == dentro:
            sel.append(b)
    if tipo == "subsecao" and not sel:
        raise ValueError(f"subseção não encontrada: {alvo}")
    return sel


def montar_estrutura() -> list[tuple[str, list[Bloco]]]:
    """Seções do modelo, cada uma com seus blocos, seguidas dos apêndices."""
    estrutura = []
    for titulo, fontes in SECOES_PET:
        bs: list[Bloco] = []
        for arquivo, modo in fontes:
            bs.extend(_selecionar(_blocos_de(arquivo), modo))
        estrutura.append((titulo, bs))
    return estrutura


def _resumo() -> str:
    for b in _blocos_de("01-resumo"):
        if isinstance(b, Paragrafo):
            return b.conteudo
    raise ValueError("resumo não encontrado")


def _apendices() -> list[Bloco]:
    bs = _blocos_de(APENDICES)
    return [b for b in bs if not isinstance(b, Apendice)]


# ---------------------------------------------------------------------------
# Numeração
# ---------------------------------------------------------------------------


def numerar(estrutura, apendices) -> tuple[dict[str, str], dict[int, str]]:
    """Rótulo -> número no documento final, e id(bloco) -> número exibido."""
    rotulos: dict[str, str] = {}
    numeros: dict[int, str] = {}
    contadores = {"tab": 0, "fig": 0, "cod": 0}

    def legenda(b):
        if isinstance(b, Tabela) and b.legenda:
            contadores["tab"] += 1
            n = f"{contadores['tab']:02d}"
        elif isinstance(b, Figura):
            contadores["fig"] += 1
            n = f"{contadores['fig']:02d}"
        elif isinstance(b, Codigo):
            contadores["cod"] += 1
            n = f"{contadores['cod']:02d}"
        else:
            return
        numeros[id(b)] = n
        if b.rotulo:
            rotulos[b.rotulo] = n

    for s, (titulo, bs) in enumerate(estrutura, start=1):
        pilha = [s]
        for b in bs:
            if isinstance(b, Titulo):
                nivel = b.nivel
                pilha = pilha[: nivel - 1]
                while len(pilha) < nivel - 1:
                    pilha.append(1)
                pilha.append(pilha_contador(numeros, tuple(pilha)))
                n = ".".join(str(x) for x in pilha)
                numeros[id(b)] = n
                if b.rotulo:
                    rotulos[b.rotulo] = n
            else:
                legenda(b)
    letra = ord("A")
    for b in apendices:
        if isinstance(b, Titulo) and b.nivel == 1:
            numeros[id(b)] = chr(letra)
            if b.rotulo:
                rotulos[b.rotulo] = chr(letra)
            letra += 1
        else:
            legenda(b)
    return rotulos, numeros


def pilha_contador(numeros: dict, prefixo: tuple) -> int:
    """Próximo número de subseção sob `prefixo` (guardado em `numeros` pela chave do prefixo)."""
    chave = ("contador",) + prefixo
    numeros[chave] = numeros.get(chave, 0) + 1
    return numeros[chave]


# ---------------------------------------------------------------------------
# Escrita no modelo
# ---------------------------------------------------------------------------


def _compacto(p: Paragraph) -> None:
    """Espaçamento simples e sem recuo, para células de tabela e código."""
    fmt = p.paragraph_format
    fmt.first_line_indent = Cm(0)
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing = 1.0


class Montador:
    """Preenche uma cópia do modelo clonando os parágrafos-exemplo dele."""

    def __init__(self, modelo: Path):
        self.doc = docx.Document(modelo)
        ps = self.doc.paragraphs

        def achar(prefixo: str, desde: int = 0) -> int:
            return next(i for i, p in enumerate(ps) if i >= desde and p.text.startswith(prefixo))

        i_leg = achar("Imagem 01")
        self.ex = {
            "cabecalho": ps[achar("Relatório Final")]._p,
            "titulo": ps[achar("Relatório Final") + 1]._p,
            "autores": ps[achar("Relatório Final") + 2]._p,
            "afil1": ps[achar("1\t")]._p,
            "afil2": ps[achar("5\t")]._p,
            "resumo": ps[achar("Resumo:")]._p,
            "secao": ps[achar("1. Descrição")]._p,
            "corpo": ps[achar("O minicurso de introdução ao LaTeX é")]._p,
            "item": ps[achar("Fornecer os conhecimentos")]._p,
            "legenda": ps[i_leg]._p,
            "figura": ps[i_leg + 1]._p,
            "fonte": ps[achar("Fonte:", i_leg)]._p,
        }
        self.ex = {k: copy.deepcopy(v) for k, v in self.ex.items()}
        self.corpo = self.doc.element.body
        for el in list(self.corpo):
            if el.tag != qn("w:sectPr"):
                self.corpo.remove(el)

    # -- primitivas -------------------------------------------------------

    def _novo(self, exemplar: str) -> Paragraph:
        p = copy.deepcopy(self.ex[exemplar])
        for r in p.findall(qn("w:r")) + p.findall(qn("w:hyperlink")):
            p.remove(r)
        self.corpo.insert(len(self.corpo) - 1, p)
        return Paragraph(p, self.doc._body)

    def _rpr(self, exemplar: str, indice: int = 0):
        runs = self.ex[exemplar].findall(qn("w:r"))
        rpr = runs[indice].find(qn("w:rPr")) if runs else None
        return copy.deepcopy(rpr) if rpr is not None else None

    def _run(self, p: Paragraph, texto: str, rpr, t: Trecho | None = None, tamanho: Pt | None = None) -> Run:
        r = p._p.add_r()
        if rpr is not None:
            r.insert(0, copy.deepcopy(rpr))
        run = Run(r, p)
        run.text = texto
        if t is not None:
            if t.negrito:
                run.bold = True
            if t.italico:
                run.italic = True
            if t.mono:
                run.font.name = "Courier New"
                if tamanho is None:
                    run.font.size = TAMANHO_CODIGO
                r.rPr.rFonts.set(qn("w:cs"), "Courier New")
                r.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
            if t.sobrescrito:
                run.font.superscript = True
        if tamanho is not None:
            run.font.size = tamanho
        return run

    def _trechos(self, p: Paragraph, trechos: list[Trecho], rpr, tamanho: Pt | None = None) -> None:
        for t in trechos:
            self._run(p, t.texto, rpr, t, tamanho)

    # -- partes do documento ---------------------------------------------

    def cabecalho(self, data: str) -> None:
        p = self._novo("cabecalho")
        self._run(p, f"Relatório Final – {data}", self._rpr("cabecalho"))
        p = self._novo("titulo")
        self._run(p, TITULO, self._rpr("titulo"))
        p = self._novo("autores")
        nome, sobre = self._rpr("autores", 0), self._rpr("autores", 1)
        for k, (autor, _) in enumerate(AUTORES, start=1):
            if k > 1:
                self._run(p, " & ", nome)
            self._run(p, autor, nome)
            self._run(p, str(k), sobre)
        for k, (_, afiliacao) in enumerate(AUTORES, start=1):
            exemplar = "afil1" if k == 1 else "afil2"
            p = self._novo(exemplar)
            self._run(p, str(k), self._rpr(exemplar, 0))
            self._run(p, "\t", self._rpr(exemplar, 1))
            self._run(p, afiliacao, self._rpr(exemplar, 2))

    def resumo(self, trechos: list[Trecho]) -> None:
        p = self._novo("resumo")
        self._run(p, "Resumo: ", self._rpr("resumo", 0))
        self._trechos(p, trechos, self._rpr("resumo", 1))

    def titulo(self, texto: str, nivel: int = 1) -> None:
        p = self._novo("secao")
        run = self._run(p, texto, self._rpr("secao"))
        if nivel >= 3:
            run.italic = True
        if nivel >= 4:
            run.bold = False

    def paragrafo(self, trechos: list[Trecho], centralizado: bool = False) -> None:
        p = self._novo("corpo")
        if centralizado:
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._trechos(p, trechos, self._rpr("corpo"))

    def item(self, trechos: list[Trecho], numero: int | None) -> None:
        p = self._novo("item")
        if numero is not None:
            num = p._p.pPr.find(qn("w:numPr"))
            p._p.pPr.remove(num)
            trechos = [Trecho(f"{numero}.\t")] + trechos
        self._trechos(p, trechos, self._rpr("item"))

    def legenda(self, rotulo: str, trechos: list[Trecho]) -> None:
        p = self._novo("legenda")
        rpr = self._rpr("legenda")
        self._run(p, f"{rotulo} - ", rpr)
        self._trechos(p, trechos, rpr)

    def fonte(self, texto: str = FONTE) -> None:
        self._run(self._novo("fonte"), texto, self._rpr("fonte"))

    def figura(self, png: Path) -> None:
        p = self._novo("figura")
        p.add_run().add_picture(str(png), width=LARGURA_FIGURA)

    def referencia(self, trechos: list[Trecho]) -> None:
        p = self._novo("corpo")
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(6)
        self._trechos(p, trechos, self._rpr("corpo"))

    def _tabela_vazia(self, linhas: int, colunas: int) -> Table:
        tabela = self.doc.add_table(rows=linhas, cols=colunas)
        tabela.style = self.doc.styles["Table Grid"]
        tabela.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl = tabela._tbl
        self.corpo.remove(tbl)
        self.corpo.insert(len(self.corpo) - 1, tbl)
        return tabela

    def tabela(self, tab: Tabela, ctx: Contexto) -> None:
        n_lin, n_col = len(tab.linhas), len(tab.alinhamentos)
        tabela = self._tabela_vazia(n_lin, n_col)
        tamanho = Pt(8) if tab.pequena or n_col > 7 else Pt(9)
        rpr = self._rpr("corpo")
        alinhar = {"l": WD_ALIGN_PARAGRAPH.LEFT, "c": WD_ALIGN_PARAGRAPH.CENTER, "r": WD_ALIGN_PARAGRAPH.RIGHT}
        for r, fila in enumerate(tab.linhas):
            for c, celula in enumerate(fila):
                if celula.coberta:
                    continue
                cel = tabela.cell(r, c)
                p = cel.paragraphs[0]
                p.paragraph_format.alignment = alinhar[tab.alinhamentos[c]] if celula.colunas == 1 else alinhar["c"]
                self._trechos(p, inline(celula.conteudo, ctx), rpr, tamanho)
        for r, fila in enumerate(tab.linhas):
            for c, celula in enumerate(fila):
                if celula.coberta or (celula.linhas == 1 and celula.colunas == 1):
                    continue
                a = tabela.cell(r, c)
                b = tabela.cell(r + celula.linhas - 1, c + celula.colunas - 1)
                m = a.merge(b)
                m.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                for extra in m.paragraphs[1:]:
                    if not extra.text.strip():
                        extra._p.getparent().remove(extra._p)
        for linha in tabela.rows:
            for cel in linha.cells:
                for p in cel.paragraphs:
                    _compacto(p)
        self._larguras(tabela, tab, ctx)

    @staticmethod
    def _larguras(tabela: Table, tab: Tabela, ctx: Contexto) -> None:
        """Divide a largura útil entre as colunas na proporção do texto mais longo de cada uma."""
        pesos = []
        for c in range(len(tab.alinhamentos)):
            textos = [_plano(f[c].conteudo, ctx) for f in tab.linhas if not f[c].coberta and f[c].colunas == 1]
            pesos.append(max([len(t) for t in textos] + [3]))
        pesos = [min(p, 60) for p in pesos]
        total = sum(pesos)
        larguras = [max(Cm(1.0), int(LARGURA_UTIL * p / total)) for p in pesos]
        tabela.autofit = False
        for c, largura in enumerate(larguras):
            tabela.columns[c].width = largura
            for linha in tabela.rows:
                if linha.cells[c]._tc.grid_span == 1:
                    linha.cells[c].width = largura

    def codigo(self, texto: str) -> None:
        tabela = self._tabela_vazia(1, 1)
        p = tabela.cell(0, 0).paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        _compacto(p)
        mono = Trecho("", mono=True)
        linhas = texto.rstrip("\n").split("\n")
        for k, linha in enumerate(linhas):
            # A quebra fica na mesma execução da linha: uma execução só com a
            # quebra herdaria a fonte de 12 pt e dobraria a altura da linha.
            run = self._run(p, linha, None, mono, Pt(8))
            if k < len(linhas) - 1:
                run.add_break()

    def salvar(self, saida: Path) -> None:
        self.doc.save(saida)


# ---------------------------------------------------------------------------
# Montagem
# ---------------------------------------------------------------------------


def _png(figura: str, trabalho: Path) -> Path:
    trabalho.mkdir(parents=True, exist_ok=True)
    destino = trabalho / figura
    subprocess.run(["pdftoppm", "-png", "-r", "200", "-singlefile",
                    str(RELATORIO / "figuras" / f"{figura}.pdf"), str(destino)], check=True)
    return destino.with_suffix(".png")


def _escrever_blocos(m: Montador, bs: list[Bloco], numeros, ctx: Contexto, trabalho: Path) -> None:
    contagem_enum = 0
    for b in bs:
        if not (isinstance(b, Item) and b.numerado):
            contagem_enum = 0
        if isinstance(b, Titulo):
            m.titulo(f"{numeros[id(b)]}. {_plano(b.conteudo, ctx)}", b.nivel)
        elif isinstance(b, Paragrafo):
            m.paragrafo(inline(b.conteudo, ctx), b.centralizado)
        elif isinstance(b, Item):
            contagem_enum = contagem_enum + 1 if b.numerado else 0
            m.item(inline(b.conteudo, ctx), contagem_enum if b.numerado else None)
        elif isinstance(b, Tabela):
            if b.legenda:
                m.legenda(f"Tabela {numeros[id(b)]}", inline(b.legenda, ctx))
            m.tabela(b, ctx)
            if b.legenda:
                m.fonte()
        elif isinstance(b, Figura):
            m.legenda(f"Imagem {numeros[id(b)]}", inline(b.legenda, ctx))
            m.figura(_png(b.arquivo, trabalho))
            m.fonte()
        elif isinstance(b, Codigo):
            m.legenda(f"Código {numeros[id(b)]}", inline(b.legenda, ctx))
            m.codigo(_ler_gerado(b.arquivo))
            m.fonte("Fonte: Autoria própria, código do repositório do projeto (Apêndice B).")
        else:
            raise TypeError(f"bloco inesperado: {b!r}")


def _plano(latex: str, ctx: Contexto) -> str:
    return "".join(t.texto for t in inline(latex, ctx))


def gerar(saida: Path = SAIDA, data: str | None = None, trabalho: Path | None = None) -> Path:
    """Gera o .docx do relatório final no modelo do PET."""
    data = data or dt.date.today().strftime("%d/%m/%Y")
    trabalho = trabalho or AQUI / "build"
    bib = ler_bbl((RELATORIO / "main.bbl").read_text(encoding="utf-8"))
    estrutura = montar_estrutura()
    apendices = _apendices()
    rotulos, numeros = numerar(estrutura, apendices)
    ctx = Contexto(rotulos=rotulos, bib=bib)

    m = Montador(MODELO)
    m.cabecalho(data)
    m.resumo(inline(_resumo(), ctx))
    for titulo, bs in estrutura:
        m.titulo(titulo)
        _escrever_blocos(m, bs, numeros, ctx, trabalho)
    m.titulo("Referências")
    for chave, corpo in bib.referencias.items():
        m.referencia(inline(corpo, ctx))
    for b in apendices:
        if isinstance(b, Titulo) and b.nivel == 1:
            m.titulo(f"Apêndice {numeros[id(b)]} – {_plano(b.conteudo, ctx)}")
        else:
            _escrever_blocos(m, [b], numeros, ctx, trabalho)
    m.salvar(saida)
    return saida


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", help="data do cabeçalho (DD/MM/AAAA); padrão: hoje")
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args(argv)
    print(gerar(args.saida, args.data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
