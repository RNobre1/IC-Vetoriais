"""Conversão do subconjunto de LaTeX do relatório final para blocos e trechos.

O relatório é escrito em LaTeX (`docx/relatorio_parcial/`). Este módulo lê as
seções e as transforma em blocos (títulos, parágrafos, itens, tabelas, figuras,
códigos) e o texto de cada bloco em trechos com estilo (negrito, itálico,
monoespaçado, sobrescrito), resolvendo citações e referências cruzadas.

Só cobre o que o relatório usa. Comando desconhecido levanta erro, para que
nada chegue ao documento como LaTeX cru.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field

NBSP = "\u00a0"

# ---------------------------------------------------------------------------
# Estruturas
# ---------------------------------------------------------------------------


@dataclass
class Trecho:
    texto: str
    negrito: bool = False
    italico: bool = False
    mono: bool = False
    sobrescrito: bool = False

    def estilo(self) -> tuple[bool, bool, bool, bool]:
        return (self.negrito, self.italico, self.mono, self.sobrescrito)


@dataclass
class Bibliografia:
    """Formas de citação e texto de cada entrada, na ordem do `.bbl`."""

    parentetica: dict[str, str] = field(default_factory=dict)
    textual: dict[str, str] = field(default_factory=dict)
    referencias: dict[str, str] = field(default_factory=dict)


@dataclass
class Contexto:
    rotulos: dict[str, str]
    bib: Bibliografia


@dataclass
class Titulo:
    nivel: int
    conteudo: str
    rotulo: str | None = None


@dataclass
class Paragrafo:
    conteudo: str
    centralizado: bool = False


@dataclass
class Item:
    conteudo: str
    numerado: bool


@dataclass
class Celula:
    conteudo: str = ""
    linhas: int = 1
    colunas: int = 1
    coberta: bool = False


@dataclass
class Tabela:
    linhas: list[list[Celula]]
    alinhamentos: list[str]
    legenda: str | None = None
    rotulo: str | None = None
    pequena: bool = False


@dataclass
class Figura:
    arquivo: str
    legenda: str
    rotulo: str | None = None


@dataclass
class Codigo:
    arquivo: str
    legenda: str
    rotulo: str | None = None


@dataclass
class Apendice:
    """Marca o início dos apêndices (`\\appendix`)."""


Bloco = Titulo | Paragrafo | Item | Tabela | Figura | Codigo | Apendice

# ---------------------------------------------------------------------------
# Utilitários de leitura
# ---------------------------------------------------------------------------


def grupo(s: str, i: int) -> tuple[str, int]:
    """Conteúdo do grupo `{...}` que começa em `s[i]` e a posição logo após ele."""
    if i >= len(s) or s[i] != "{":
        raise ValueError(f"esperado '{{' na posição {i}: {s[i:i + 30]!r}")
    nivel = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            nivel += 1
        elif c == "}":
            nivel -= 1
            if nivel == 0:
                return s[i + 1 : j], j + 1
        j += 1
    raise ValueError(f"grupo sem fechamento a partir de {s[i:i + 40]!r}")


def opcional(s: str, i: int) -> tuple[str | None, int]:
    """Argumento opcional `[...]` em `s[i]`, respeitando chaves internas."""
    if i >= len(s) or s[i] != "[":
        return None, i
    nivel = 0
    j = i + 1
    while j < len(s):
        c = s[j]
        if c == "{":
            nivel += 1
        elif c == "}":
            nivel -= 1
        elif c == "]" and nivel == 0:
            return s[i + 1 : j], j + 1
        j += 1
    raise ValueError("argumento opcional sem fechamento")


def sem_comentarios(s: str) -> str:
    """Remove comentários `%` (não escapados) até o fim da linha."""
    return re.sub(r"(?<!\\)%[^\n]*", "", s)


_ACENTOS = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", "c": "\u0327"}


def acentos(s: str) -> str:
    """Troca macros de acento (`{\\"u}`, `\\'{e}`, `{\\c{c}}`) pela letra acentuada."""

    def troca(m: re.Match) -> str:
        return unicodedata.normalize("NFC", m.group(2) + _ACENTOS[m.group(1)])

    s = re.sub(r"\{\\(c)\{([A-Za-z])\}\}|\\(c)\{([A-Za-z])\}",
               lambda m: unicodedata.normalize("NFC", (m.group(2) or m.group(4)) + _ACENTOS["c"]), s)
    s = re.sub(r"\{\\([\"'`^~])\{?([A-Za-z])\}?\}", troca, s)
    return re.sub(r"\\([\"'`^~])\{?([A-Za-z])\}?", troca, s)


# ---------------------------------------------------------------------------
# Bibliografia (abntex2-alf)
# ---------------------------------------------------------------------------


def _sem_chaves(s: str) -> str:
    return " ".join(acentos(s).replace("{", "").replace("}", "").split())


def ler_bbl(texto: str) -> Bibliografia:
    """Lê o `.bbl` do abntex2: formas de citação e corpo de cada referência."""
    bib = Bibliografia()
    for m in re.finditer(r"\\bibitem\[[^\]]*\]\{([^}]+)\}", texto):
        chave = m.group(1)
        i = texto.index("\\abntrefinfo", m.end()) + len("\\abntrefinfo")
        textual, i = grupo(texto, i)
        parentetica, i = grupo(texto, i)
        ano, i = grupo(texto, i)
        while texto[i].isspace():
            i += 1
        corpo, _ = grupo(texto, i)
        bib.textual[chave] = f"{_sem_chaves(textual)} ({ano})"
        bib.parentetica[chave] = f"{_sem_chaves(parentetica)}, {ano}"
        bib.referencias[chave] = " ".join(corpo.split())
    return bib


# ---------------------------------------------------------------------------
# Texto em linha
# ---------------------------------------------------------------------------

_ESCAPES = {"_": "_", "%": "%", "&": "&", "$": "$", "#": "#", "{": "{", "}": "}", " ": " "}
_ESTILOS = {
    "textbf": {"negrito": True},
    "textit": {"italico": True},
    "emph": {"italico": True},
    "code": {"mono": True},
    "texttt": {"mono": True},
    "url": {},
}
_SIMBOLOS_MAT = {
    "times": "×", "geq": "≥", "leq": "≤", "in": "∈", "Delta": "Δ", "bullet": "●", "cdot": "·",
}


def _mesclar(trechos: list[Trecho]) -> list[Trecho]:
    out: list[Trecho] = []
    for t in trechos:
        if not t.texto:
            continue
        if out and out[-1].estilo() == t.estilo():
            out[-1].texto += t.texto
        else:
            out.append(t)
    return out


def _com(estilo: dict, **mais) -> dict:
    novo = dict(estilo)
    novo.update(mais)
    return novo


def _matematica(s: str, estilo: dict) -> list[Trecho]:
    out: list[Trecho] = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:])
            nome = m.group(1)
            i += len(m.group(0))
            if nome in _SIMBOLOS_MAT:
                out.append(Trecho(_SIMBOLOS_MAT[nome], **estilo))
            elif nome in ("{", "}", "_", "%"):
                out.append(Trecho(nome, **estilo))
            else:
                raise ValueError(f"comando matemático não suportado: \\{nome}")
        elif c == "^":
            i += 1
            if s[i] == "{":
                conteudo, i = grupo(s, i)
            else:
                conteudo, i = s[i], i + 1
            for t in _matematica(conteudo, _com(estilo, sobrescrito=True)):
                t.texto = t.texto.replace("-", "−")
                out.append(t)
        elif c == "{":
            conteudo, i = grupo(s, i)
            out.extend(_matematica(conteudo, estilo))
        elif c == "_":
            raise ValueError("subscrito em modo matemático não suportado")
        else:
            out.append(Trecho(c, **estilo))
            i += 1
    return out


def _citacao(chaves: str, ctx: Contexto, textual: bool) -> str:
    lista = [k.strip() for k in chaves.split(",") if k.strip()]
    if textual:
        return "; ".join(ctx.bib.textual[k] for k in lista)
    return "(" + "; ".join(ctx.bib.parentetica[k] for k in lista) + ")"


def _parse(s: str, ctx: Contexto, estilo: dict) -> list[Trecho]:
    out: list[Trecho] = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:])
            nome = m.group(1)
            i += len(m.group(0))
            if nome in _ESCAPES:
                out.append(Trecho(_ESCAPES[nome], **estilo))
            elif nome in _ESTILOS:
                conteudo, i = grupo(s, i)
                out.extend(_parse(conteudo, ctx, _com(estilo, **_ESTILOS[nome])))
            elif nome in ("cite", "citeonline"):
                conteudo, i = grupo(s, i)
                out.append(Trecho(_citacao(conteudo, ctx, nome == "citeonline"), **estilo))
            elif nome == "ref":
                conteudo, i = grupo(s, i)
                out.append(Trecho(ctx.rotulos[conteudo], **estilo))
            elif nome == "allowbreak":
                if s.startswith("{}", i):
                    i += 2
            elif nome == "textunderscore":
                out.append(Trecho("_", **estilo))
            elif nome == "ldots":
                out.append(Trecho("…", **estilo))
            else:
                raise ValueError(f"comando LaTeX não suportado: \\{nome}")
        elif c == "{":
            conteudo, i = grupo(s, i)
            out.extend(_parse(conteudo, ctx, estilo))
        elif c == "}":
            raise ValueError(f"chave sem abertura em {s[max(0, i - 30):i + 10]!r}")
        elif c == "$":
            j = s.index("$", i + 1)
            out.extend(_matematica(s[i + 1 : j], estilo))
            i = j + 1
        elif c == "~":
            out.append(Trecho(NBSP, **estilo))
            i += 1
        elif s.startswith("---", i):
            out.append(Trecho("—", **estilo))
            i += 3
        elif s.startswith("--", i):
            out.append(Trecho("–", **estilo))
            i += 2
        elif c.isspace():
            j = i
            while j < len(s) and s[j].isspace():
                j += 1
            out.append(Trecho(" ", **estilo))
            i = j
        else:
            out.append(Trecho(c, **estilo))
            i += 1
    return out


def inline(latex: str, ctx: Contexto) -> list[Trecho]:
    """Converte texto em linha em trechos com estilo, resolvendo citações e referências."""
    s = acentos(latex)
    # O modelo do PET chama as figuras de "Imagem".
    s = re.sub(r"\bFigura(s?)~\\ref", lambda m: f"Imagem{'ns' if m.group(1) else ''}~\\ref", s)
    s = s.replace("Imagemns", "Imagens")
    return _mesclar(_parse(s, ctx, {}))


# ---------------------------------------------------------------------------
# Tabelas
# ---------------------------------------------------------------------------


def colunas(spec: str) -> list[str]:
    """Alinhamento de cada coluna (`l`, `c`, `r`) a partir da especificação do tabular."""
    while "*{" in spec:
        i = spec.index("*{")
        n, j = grupo(spec, i + 1)
        rep, k = grupo(spec, j)
        spec = spec[:i] + rep * int(n) + spec[k:]
    out: list[str] = []
    prefixo: str | None = None
    i = 0
    while i < len(spec):
        c = spec[i]
        if c == ">":
            conteudo, i = grupo(spec, i + 1)
            prefixo = "c" if "centering" in conteudo else "r" if "raggedleft" in conteudo else "l"
            continue
        if c in "lcr":
            out.append(prefixo or c)
            prefixo = None
        elif c == "X":
            out.append(prefixo or "l")
            prefixo = None
        elif c in "pmb":
            _, i = grupo(spec, i + 1)
            out.append(prefixo or "l")
            prefixo = None
            continue
        i += 1
    return out


def _celula(texto: str) -> Celula:
    texto = texto.strip()
    m = re.match(r"\\multicolumn\{(\d+)\}", texto)
    if m:
        _, i = grupo(texto, m.end())
        conteudo, _ = grupo(texto, i)
        celula = _celula(conteudo)
        celula.colunas = int(m.group(1))
        return celula
    m = re.match(r"\\multirow\{(\d+)\}\{[^}]*\}", texto)
    if m:
        conteudo, _ = grupo(texto, m.end())
        celula = _celula(conteudo)
        celula.linhas = int(m.group(1))
        return celula
    return Celula(texto)


def montar_tabela(corpo: str, spec: str, ler_arquivo: Callable[[str], str]) -> Tabela:
    """Monta a grade de um tabular, expandindo `\\linhasgeradas` e as células mescladas."""
    corpo = re.sub(r"\\linhasgeradas\{([^}]+)\}", lambda m: ler_arquivo(m.group(1)), corpo)
    corpo = re.sub(r"\\cline\{[^}]*\}|\\hline", "", corpo)
    alinhamentos = colunas(spec)
    n = len(alinhamentos)
    linhas_fonte = [r.strip() for r in re.split(r"\\\\", corpo)]
    linhas_fonte = [r for r in linhas_fonte if r]
    cobertas: set[tuple[int, int]] = set()
    grade: list[list[Celula]] = []
    for r, linha in enumerate(linhas_fonte):
        fontes = re.split(r"(?<!\\)&", linha)
        fila: list[Celula] = []
        col = 0
        for texto in fontes:
            while (r, col) in cobertas and col < n:
                if texto.strip():
                    raise ValueError(f"célula coberta com conteúdo na linha {r}: {texto!r}")
                fila.append(Celula(coberta=True))
                col += 1
                texto = None
                break
            if texto is None:
                continue
            celula = _celula(texto)
            fila.append(celula)
            for dc in range(1, celula.colunas):
                fila.append(Celula(coberta=True))
            for dr in range(1, celula.linhas):
                cobertas.add((r + dr, col))
            col += celula.colunas
        while len(fila) < n:
            fila.append(Celula(coberta=(r, len(fila)) in cobertas))
        if len(fila) != n:
            raise ValueError(f"linha {r} com {len(fila)} colunas, esperado {n}: {linha!r}")
        grade.append(fila)
    return Tabela(linhas=grade, alinhamentos=alinhamentos)


# ---------------------------------------------------------------------------
# Blocos
# ---------------------------------------------------------------------------

_NIVEIS = {"section": 1, "subsection": 2, "subsubsection": 3}
_IGNORADOS = {
    "renewcommand": 2, "setlength": 2, "vspace": 1, "addcontentsline": 3,
    "centering": 0, "noindent": 0, "footnotesize": 0, "small": 0, "newpage": 0, "clearpage": 0,
}


def _opcoes(texto: str) -> dict[str, str]:
    out: dict[str, str] = {}
    i = 0
    while i < len(texto):
        m = re.match(r"\s*([A-Za-z]+)\s*=\s*", texto[i:])
        if not m:
            break
        i += m.end()
        if texto[i] == "{":
            valor, i = grupo(texto, i)
        else:
            j = texto.find(",", i)
            j = len(texto) if j < 0 else j
            valor, i = texto[i:j].strip(), j
        out[m.group(1)] = valor
        while i < len(texto) and texto[i] in ", ":
            i += 1
    return out


def _tabela_de(ambiente: str, ler_arquivo: Callable[[str], str]) -> Tabela:
    m = re.search(r"\\begin\{(tabularx?)\}", ambiente)
    i = m.end()
    if m.group(1) == "tabularx":
        _, i = grupo(ambiente, i)
    spec, i = grupo(ambiente, i)
    fim = ambiente.index(f"\\end{{{m.group(1)}}}", i)
    tabela = montar_tabela(ambiente[i:fim], spec, ler_arquivo)
    if "\\caption" in ambiente:
        tabela.legenda, _ = grupo(ambiente, ambiente.index("\\caption") + len("\\caption"))
    rotulo = re.search(r"\\label\{([^}]+)\}", ambiente)
    tabela.rotulo = rotulo.group(1) if rotulo else None
    tabela.pequena = "\\footnotesize" in ambiente or "\\small" in ambiente
    return tabela


def blocos(texto: str, ler_arquivo: Callable[[str], str]) -> list[Bloco]:
    """Divide uma seção do relatório em blocos, na ordem do texto."""
    s = sem_comentarios(texto)
    out: list[Bloco] = []
    linhas: list[str] = []

    def fechar_paragrafo() -> None:
        conteudo = " ".join(" ".join(linhas).split())
        if conteudo:
            out.append(Paragrafo(conteudo))
        linhas.clear()

    p = 0
    while p < len(s):
        q = p
        while q < len(s) and s[q].isspace():
            q += 1
        if q >= len(s):
            break
        if s.count("\n", p, q) >= 2:
            fechar_paragrafo()
        resto = s[q:]
        m = re.match(r"\\(section|subsection|subsubsection)\*?", resto)
        if m:
            fechar_paragrafo()
            conteudo, fim = grupo(s, q + m.end())
            titulo = Titulo(_NIVEIS[m.group(1)], " ".join(conteudo.split()))
            rot = re.match(r"\s*\\label\{([^}]+)\}", s[fim:])
            if rot:
                titulo.rotulo = rot.group(1)
                fim += rot.end()
            out.append(titulo)
            p = fim
            continue
        m = re.match(r"\\begin\{([A-Za-z]+)\}", resto)
        if m:
            fechar_paragrafo()
            nome = m.group(1)
            fim = s.index(f"\\end{{{nome}}}", q) + len(f"\\end{{{nome}}}")
            ambiente = s[q:fim]
            if nome in ("itemize", "enumerate"):
                interior = ambiente[len(m.group(0)) : -len(f"\\end{{{nome}}}")]
                for parte in re.split(r"\\item\b", interior)[1:]:
                    out.append(Item(" ".join(parte.split()), numerado=nome == "enumerate"))
            elif nome == "table" or nome.startswith("tabular"):
                out.append(_tabela_de(ambiente, ler_arquivo))
            elif nome == "center":
                interior = ambiente[len(m.group(0)) : -len("\\end{center}")]
                out.append(Paragrafo(" ".join(interior.split()), centralizado=True))
            elif nome == "figure":
                arquivo = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", ambiente).group(1)
                legenda, _ = grupo(ambiente, ambiente.index("\\caption") + len("\\caption"))
                rotulo = re.search(r"\\label\{([^}]+)\}", ambiente)
                out.append(Figura(arquivo, " ".join(legenda.split()), rotulo.group(1) if rotulo else None))
            else:
                raise ValueError(f"ambiente não suportado: {nome}")
            p = fim
            continue
        if resto.startswith("\\lstinputlisting"):
            fechar_paragrafo()
            opc, i = opcional(s, q + len("\\lstinputlisting"))
            arquivo, fim = grupo(s, i)
            opcoes = _opcoes(opc or "")
            out.append(Codigo(arquivo, " ".join(opcoes.get("caption", "").split()), opcoes.get("label")))
            p = fim
            continue
        if resto.startswith("\\appendix"):
            fechar_paragrafo()
            out.append(Apendice())
            p = q + len("\\appendix")
            continue
        m = re.match(r"\\([A-Za-z]+)", resto)
        if m and m.group(1) in _IGNORADOS:
            i = q + m.end()
            for _ in range(_IGNORADOS[m.group(1)]):
                while s[i].isspace():
                    i += 1
                _, i = grupo(s, i)
            p = i
            continue
        fim = s.find("\n", q)
        fim = len(s) if fim < 0 else fim
        linhas.append(s[q:fim])
        p = fim
    fechar_paragrafo()
    return out
