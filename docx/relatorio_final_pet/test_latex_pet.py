"""Testes do conversor do subconjunto de LaTeX usado no relatório (`latex_pet`)."""

import unittest

from latex_pet import (
    Bibliografia,
    Contexto,
    Figura,
    Item,
    Paragrafo,
    Tabela,
    Titulo,
    Codigo,
    acentos,
    blocos,
    colunas,
    inline,
    ler_bbl,
    montar_tabela,
    sem_comentarios,
)

NBSP = "\u00a0"

BBL = r"""
\begin{thebibliography}{}
\bibitem[{AEROSPIKE} 2025]{aerospike2025}
\abntrefinfo{{AEROSPIKE}}{{AEROSPIKE}}{2025}
{{AEROSPIKE}. \emph{Best practices for database benchmarking}. 2025. Aerospike Blog.
Disponível em: \url{https://www.aerospike.com/}. Acesso em: 9 dez. 2025.}

\bibitem[Aum{\"u}ller, Bernhardsson e Faithfull 2020]{aumuller2020annbench}
\abntrefinfo{Aum{\"u}ller, Bernhardsson e Faithfull}{AUM{\"U}LLER; BERNHARDSSON; FAITHFULL}{2020}
{AUM{\"U}LLER, M.; BERNHARDSSON, E.; FAITHFULL, A. {ANN-Benchmarks}: A tool.
\emph{Information Systems}, v.~87, p. 101374, 2020.}
\end{thebibliography}
"""


def texto(trechos):
    return "".join(t.texto for t in trechos)


def ctx(**rotulos):
    return Contexto(rotulos=rotulos, bib=ler_bbl(BBL))


class TestAcentos(unittest.TestCase):
    def test_macros_de_acento_viram_letras(self):
        self.assertEqual(acentos(r"AUM{\"U}LLER"), "AUMÜLLER")
        self.assertEqual(acentos(r"Aum{\"u}ller"), "Aumüller")
        self.assertEqual(acentos(r"Jos{\'e} Gon{\c{c}}alves s{\~a}o"), "José Gonçalves são")


class TestBibliografia(unittest.TestCase):
    def test_le_formas_de_citacao_e_texto_na_ordem_do_bbl(self):
        bib = ler_bbl(BBL)
        self.assertEqual(list(bib.parentetica), ["aerospike2025", "aumuller2020annbench"])
        self.assertEqual(bib.parentetica["aumuller2020annbench"], "AUMÜLLER; BERNHARDSSON; FAITHFULL, 2020")
        self.assertEqual(bib.textual["aumuller2020annbench"], "Aumüller, Bernhardsson e Faithfull (2020)")
        self.assertTrue(bib.referencias["aumuller2020annbench"].startswith("AUM{\\\"U}LLER, M.;"))

    def test_entrada_sem_autor_pessoal(self):
        bib = ler_bbl(BBL)
        self.assertEqual(bib.parentetica["aerospike2025"], "AEROSPIKE, 2025")
        self.assertEqual(bib.textual["aerospike2025"], "AEROSPIKE (2025)")


class TestInline(unittest.TestCase):
    def test_estilos(self):
        t = inline(r"um \textbf{dois} e \textit{três \textbf{quatro}}", ctx())
        self.assertEqual(texto(t), "um dois e três quatro")
        negritos = [x.texto for x in t if x.negrito]
        italicos = [x.texto for x in t if x.italico]
        self.assertEqual(negritos, ["dois", "quatro"])
        self.assertEqual(italicos, ["três ", "quatro"])

    def test_codigo_e_escapes(self):
        t = inline(r"use \code{max\_parallel\_maintenance\_workers} com 50\% \& mais", ctx())
        self.assertEqual(texto(t), "use max_parallel_maintenance_workers com 50% & mais")
        self.assertEqual([x.texto for x in t if x.mono], ["max_parallel_maintenance_workers"])

    def test_tracos_e_espaco_inseparavel(self):
        self.assertEqual(texto(inline(r"a --- b -- c~d", ctx())), f"a — b – c{NBSP}d")

    def test_citacoes(self):
        self.assertEqual(
            texto(inline(r"visto \cite{aerospike2025,aumuller2020annbench}.", ctx())),
            "visto (AEROSPIKE, 2025; AUMÜLLER; BERNHARDSSON; FAITHFULL, 2020).",
        )
        self.assertEqual(
            texto(inline(r"\citeonline{aumuller2020annbench} mostram", ctx())),
            "Aumüller, Bernhardsson e Faithfull (2020) mostram",
        )

    def test_citacao_desconhecida_falha(self):
        with self.assertRaises(KeyError):
            inline(r"\cite{inexistente}", ctx())

    def test_referencias_cruzadas(self):
        c = ctx(**{"tab:x": "05", "sec:y": "4.3", "fig:z": "01", "cod:w": "02", "ap:k": "B"})
        self.assertEqual(texto(inline(r"Tabela~\ref{tab:x}", c)), f"Tabela{NBSP}05")
        self.assertEqual(texto(inline(r"Seção~\ref{sec:y}", c)), f"Seção{NBSP}4.3")
        self.assertEqual(texto(inline(r"a Figura~\ref{fig:z}", c)), f"a Imagem{NBSP}01")
        self.assertEqual(texto(inline(r"Código~\ref{cod:w} e Apêndice~\ref{ap:k}", c)),
                         f"Código{NBSP}02 e Apêndice{NBSP}B")

    def test_rotulo_desconhecido_falha(self):
        with self.assertRaises(KeyError):
            inline(r"Tabela~\ref{tab:nao}", ctx())

    def test_matematica(self):
        self.assertEqual(texto(inline(r"$M = 16$ e $ef\_search \in \{16, 32\}$", ctx())),
                         "M = 16 e ef_search ∈ {16, 32}")
        self.assertEqual(texto(inline(r"$\geq$ $\leq$ $|\Delta|$ $\bullet$ $\times$", ctx())),
                         "≥ ≤ |Δ| ● ×")
        t = inline(r"$5{,}0 \times 10^{-7}$", ctx())
        self.assertEqual(texto(t), "5,0 × 10−7")
        self.assertEqual([x.texto for x in t if x.sobrescrito], ["−7"])

    def test_quebras_e_grupos_vazios_somem(self):
        self.assertEqual(texto(inline(r"sentence-\allowbreak{}transformers {}fim", ctx())),
                         "sentence-transformers fim")


class TestComentarios(unittest.TestCase):
    def test_remove_comentario_mas_nao_percentual(self):
        self.assertEqual(sem_comentarios("50\\% do total % nota\n% linha inteira\nfim"), "50\\% do total \n\nfim")


class TestColunas(unittest.TestCase):
    def test_especificacoes(self):
        self.assertEqual(colunas("|l|r|r|"), ["l", "r", "r"])
        self.assertEqual(colunas(r"|c|*{3}{>{\centering\arraybackslash}X|}"), ["c", "c", "c", "c"])
        self.assertEqual(colunas("|l|X|X|"), ["l", "l", "l"])


class TestTabela(unittest.TestCase):
    def test_multirow_multicolumn_e_linhas_geradas(self):
        corpo = (
            r"\hline" "\n"
            r"\multirow{2}{*}{\textbf{Sistema}} & \multicolumn{2}{c|}{\textbf{Recall}} \\" "\n"
            r"\cline{2-3}" "\n"
            r" & \textbf{Padrão} & \textbf{Eq.} \\" "\n"
            r"\hline" "\n"
            r"\linhasgeradas{gerado/t.tex}" "\n"
        )
        gerado = "\\multirow{2}{*}{pgvector}\n & 0,1 & 0,2 \\\\\n & 0,3 & 0,4 \\\\\n\\hline\n"
        tab = montar_tabela(corpo, "|l|r|r|", lambda nome: gerado)
        self.assertEqual(tab.alinhamentos, ["l", "r", "r"])
        self.assertEqual(len(tab.linhas), 4)
        sistema = tab.linhas[0][0]
        self.assertEqual((sistema.conteudo, sistema.linhas, sistema.colunas), (r"\textbf{Sistema}", 2, 1))
        recall = tab.linhas[0][1]
        self.assertEqual((recall.conteudo, recall.colunas), (r"\textbf{Recall}", 2))
        self.assertTrue(tab.linhas[0][2].coberta)
        self.assertTrue(tab.linhas[1][0].coberta)
        self.assertEqual(tab.linhas[2][0].conteudo, "pgvector")
        self.assertEqual(tab.linhas[2][0].linhas, 2)
        self.assertTrue(tab.linhas[3][0].coberta)
        self.assertEqual(tab.linhas[3][2].conteudo, "0,4")


class TestBlocos(unittest.TestCase):
    def test_estrutura(self):
        fonte = r"""
\section{Introdução}
\label{sec:intro}

Primeiro parágrafo
em duas linhas.

\subsection{Sub}
\begin{itemize}
    \item Um \textit{item};
    \item Outro.
\end{itemize}

\begin{enumerate}
    \item Primeiro.
\end{enumerate}

\begin{table}[H]
\centering
\caption{Legenda da tabela.}
\label{tab:t}
\footnotesize
\begin{tabular}{|l|r|}
\hline
\textbf{A} & \textbf{B} \\
\hline
x & 1 \\
\hline
\end{tabular}
\end{table}

\begin{figure}[H]
\centering
\includegraphics[width=\textwidth]{fig_x}
\caption{Legenda da figura.}
\label{fig:x}
\end{figure}

\lstinputlisting[caption={Legenda do código.},label={cod:y}]{gerado/codigo_y.txt}
"""
        bs = blocos(fonte, lambda nome: "")
        tipos = [type(b).__name__ for b in bs]
        self.assertEqual(tipos, ["Titulo", "Paragrafo", "Titulo", "Item", "Item", "Item", "Tabela", "Figura", "Codigo"])
        self.assertEqual((bs[0].nivel, bs[0].conteudo, bs[0].rotulo), (1, "Introdução", "sec:intro"))
        self.assertEqual(bs[1].conteudo, "Primeiro parágrafo em duas linhas.")
        self.assertEqual((bs[3].numerado, bs[5].numerado), (False, True))
        self.assertEqual((bs[6].legenda, bs[6].rotulo, bs[6].pequena), ("Legenda da tabela.", "tab:t", True))
        self.assertEqual((bs[7].arquivo, bs[7].rotulo), ("fig_x", "fig:x"))
        self.assertEqual((bs[8].arquivo, bs[8].rotulo, bs[8].legenda), ("gerado/codigo_y.txt", "cod:y", "Legenda do código."))

    def test_ambiente_center_vira_paragrafo_centralizado(self):
        bs = blocos("Antes.\n\n\\begin{center}\n\\url{https://exemplo.org}\n\\end{center}\n\nDepois.\n", lambda n: "")
        self.assertEqual([type(b).__name__ for b in bs], ["Paragrafo", "Paragrafo", "Paragrafo"])
        self.assertEqual((bs[1].conteudo, bs[1].centralizado), ("\\url{https://exemplo.org}", True))
        self.assertFalse(bs[0].centralizado)

    def test_comandos_de_layout_sao_ignorados(self):
        fonte = "\\renewcommand{\\arraystretch}{1.2}\n\\setlength{\\tabcolsep}{4pt}\n\\vspace{0.6em}\n\nTexto.\n"
        bs = blocos(fonte, lambda nome: "")
        self.assertEqual([type(b).__name__ for b in bs], ["Paragrafo"])
        self.assertEqual(bs[0].conteudo, "Texto.")


if __name__ == "__main__":
    unittest.main()
