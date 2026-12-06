"""Gera o planejamento de 2027 no modelo de planejamento do PET-IEG.

O texto vem de `conteudo.py`. O script preenche uma cópia do modelo oficial,
que fica em `modelo/` e não é versionado, usando os estilos dele (MDPI_*):
títulos, listas e referências numeradas saem dos estilos, e a tabela do
cronograma é a do próprio modelo, com uma linha por etapa.

    python gerar_docx.py [--saida arquivo.docx]
"""

from __future__ import annotations

import argparse
import copy
import re
from pathlib import Path

import docx
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

import conteudo

AQUI = Path(__file__).resolve().parent
MODELO = AQUI / "modelo" / "modelo_planejamento.docx"
SAIDA = AQUI / "Planejamento_PET_2027_RafaelNobre.docx"
MARCA = "●"


def palavras(texto: str) -> int:
    return len(re.sub(r"\*", "", texto).split())


def _trechos(texto: str) -> list[tuple[str, bool]]:
    """Divide o texto em (trecho, itálico) pela marcação *texto*."""
    partes = re.split(r"(\*[^*]+\*)", texto)
    return [(p[1:-1], True) if p.startswith("*") and p.endswith("*") else (p, False) for p in partes if p]


class Montador:
    def __init__(self, modelo: Path):
        self.doc = docx.Document(modelo)
        self.tabela_modelo = copy.deepcopy(self.doc.tables[0]._tbl)
        self.corpo = self.doc.element.body
        for el in list(self.corpo):
            if el.tag != qn("w:sectPr"):
                self.corpo.remove(el)

    def paragrafo(self, estilo: str, texto: str = "", negrito_inicial: str | None = None) -> Paragraph:
        p = self.doc.add_paragraph(style=estilo)
        if negrito_inicial:
            p.add_run(negrito_inicial).bold = True
        for trecho, italico in _trechos(texto):
            p.add_run(trecho).italic = italico or None
        return p

    def autores(self) -> None:
        p = self.doc.add_paragraph(style="MDPI_1.3_authornames")
        for k, (nome, _) in enumerate(conteudo.AUTORES, start=1):
            if k > 1:
                p.add_run(" & ")
            p.add_run(nome)
            p.add_run(str(k)).font.superscript = True
        for k, (_, afiliacao) in enumerate(conteudo.AUTORES, start=1):
            p = self.doc.add_paragraph(style="MDPI_1.6_affiliation")
            p.add_run(str(k)).font.superscript = True
            p.add_run("\t" + afiliacao)

    def cronograma(self) -> None:
        tbl = copy.deepcopy(self.tabela_modelo)
        self.corpo.insert(len(self.corpo) - 1, tbl)
        tabela = Table(tbl, self.doc._body)
        prototipo = copy.deepcopy(tabela.rows[1]._tr)
        for linha in list(tabela.rows)[1:]:
            tbl.remove(linha._tr)
        for k, (_, meses) in enumerate(conteudo.ETAPAS, start=1):
            tr = copy.deepcopy(prototipo)
            tbl.append(tr)
            celulas = tabela.rows[k].cells
            for c, celula in enumerate(celulas):
                self._texto_celula(celula, str(k) if c == 0 else (MARCA if c in meses else ""))

    @staticmethod
    def _texto_celula(celula, texto: str) -> None:
        p = celula.paragraphs[0]
        runs = p.runs
        if runs:
            runs[0].text = texto
            for r in runs[1:]:
                r._r.getparent().remove(r._r)
        else:
            p.add_run(texto)
        for extra in celula.paragraphs[1:]:
            extra._p.getparent().remove(extra._p)

    def salvar(self, saida: Path) -> None:
        self.doc.save(saida)


def gerar(saida: Path = SAIDA) -> Path:
    m = Montador(MODELO)
    m.paragrafo("MDPI_1.1_article_type", conteudo.CABECALHO)
    m.paragrafo("MDPI_1.2_title", conteudo.TITULO)
    m.autores()
    m.paragrafo("MDPI_1.7_abstract", conteudo.RESUMO, negrito_inicial="Resumo: ")
    m.paragrafo("MDPI_1.9_line")
    for titulo, blocos in conteudo.SECOES:
        m.paragrafo("MDPI_2.1_heading1", titulo)
        for tipo, texto in blocos:
            if tipo == "p":
                m.paragrafo("MDPI_3.1_text", texto)
            elif tipo == "item":
                m.paragrafo("MDPI_3.8_bullet", texto)
            elif tipo == "apos_lista":
                m.paragrafo("MDPI_3.6_text_after_list", texto)
            elif tipo == "etapas":
                for k, (descricao, _) in enumerate(conteudo.ETAPAS, start=1):
                    m.paragrafo("MDPI_3.8_bullet", f"Etapa {k} – {descricao}")
            elif tipo == "cronograma":
                m.cronograma()
            else:
                raise ValueError(f"tipo de bloco desconhecido: {tipo}")
    m.paragrafo("MDPI_2.1_heading1", "Referências")
    for ref in conteudo.REFERENCIAS:
        m.paragrafo("MDPI_7.1_References", ref)
    m.salvar(saida)
    return saida


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args(argv)
    print(gerar(args.saida))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
