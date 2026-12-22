"""Testes do relatório final gerado no modelo do PET (`gerar_docx`).

Usam o modelo oficial em `modelo/`, que não é versionado (traz nomes e e-mails
de terceiros); sem ele, os testes são pulados.
"""

import re
import tempfile
import unittest
from pathlib import Path

import docx

from gerar_docx import AUTORES, MODELO, SECOES_PET, gerar

AQUI = Path(__file__).parent
RELATORIO = AQUI.parent / "relatorio_parcial"


class TestFonteUnicaDosAutores(unittest.TestCase):
    def test_nenhum_gerador_guarda_email_proprio(self):
        # O orientador corrigiu a afiliação no plano de 2027 e o relatório ficou com a antiga,
        # porque cada gerador tinha a sua lista. E-mail só pode estar em autores_pet.py.
        email = re.compile(r"[\w.+-]+@[\w-]+\.[a-z.]+")
        fontes = [p for p in AQUI.parent.glob("*/*.py") if not p.name.startswith("test_")]
        self.assertTrue(fontes)
        com_email = [str(p.relative_to(AQUI.parent)) for p in fontes if email.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(com_email, [])


@unittest.skipUnless(MODELO.exists(), f"modelo ausente: {MODELO}")
class TestRelatorioGerado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.saida = Path(cls.tmp.name) / "relatorio.docx"
        gerar(cls.saida, data="06/12/2026", trabalho=Path(cls.tmp.name) / "build")
        cls.doc = docx.Document(cls.saida)
        cls.textos = [p.text for p in cls.doc.paragraphs]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_cabecalho_titulo_e_autores(self):
        self.assertEqual(self.textos[0], "Relatório Final – 06/12/2026")
        self.assertTrue(self.textos[1].startswith("Comparação de Desempenho de Soluções de Bancos de Dados Vetoriais"))
        self.assertIn("Rafael Nobre de Souza", self.textos[2])
        self.assertIn("Celson Pantoja Lima", self.textos[2])
        self.assertTrue(self.textos[5].startswith("Resumo: "))

    def test_afiliacoes_vem_da_lista_unica_de_autores(self):
        self.assertEqual(self.textos[3:5], [f"{k}\t{afil}" for k, (_, afil) in enumerate(AUTORES, start=1)])
        self.assertIn("Programa de Computação, IEG/UFOPA; celson.lima@ufopa.edu.br", self.textos[4])

    def test_secoes_do_modelo_na_ordem(self):
        principais = [t for t in self.textos if re.match(r"^\d\. ", t)]
        self.assertEqual(principais, [titulo for titulo, _ in SECOES_PET])
        depois = [t for t in self.textos if t == "Referências" or t.startswith("Apêndice ")]
        self.assertEqual(depois[0], "Referências")
        self.assertEqual([t[:10] for t in depois[1:]], ["Apêndice A", "Apêndice B"])

    def test_tabelas_imagens_e_codigos_numerados_em_sequencia(self):
        for tipo, total in (("Tabela", 17), ("Imagem", 4), ("Código", 2)):
            legendas = [t for t in self.textos if re.match(rf"^{tipo} \d\d - ", t)]
            self.assertEqual([t[len(tipo) + 1 : len(tipo) + 3] for t in legendas],
                             [f"{i:02d}" for i in range(1, total + 1)], tipo)
        imagens = self.doc.inline_shapes
        self.assertEqual(len(imagens), 4)

    def test_cada_legenda_tem_fonte(self):
        for i, t in enumerate(self.textos):
            if re.match(r"^(Tabela|Imagem|Código) \d\d - ", t):
                seguintes = [x for x in self.textos[i + 1 : i + 3] if x.startswith("Fonte: ")]
                self.assertTrue(seguintes, t[:40])

    def test_nada_de_latex_cru(self):
        todos = list(self.textos)
        for tabela in self.doc.tables:
            for linha in tabela.rows:
                for celula in linha.cells:
                    todos.append(celula.text)
        codigos = {(AQUI.parent / "relatorio_parcial" / "gerado" / f).read_text()
                   for f in ("codigo_indice.txt", "codigo_filtro.txt")}
        for t in todos:
            if any(t.strip() and t.strip() in c for c in codigos):
                continue
            self.assertNotRegex(t, r"\\[A-Za-z]+|\$|\?\?|~", t[:80])

    def test_referencias_completas(self):
        i = self.textos.index("Referências")
        j = next(k for k, t in enumerate(self.textos) if t.startswith("Apêndice A"))
        refs = [t for t in self.textos[i + 1 : j] if t.strip()]
        self.assertEqual(len(refs), 20)
        self.assertEqual(refs, sorted(refs, key=lambda r: r.casefold()))

    def test_secoes_numeradas_resolvem_referencias(self):
        corpo = "\n".join(self.textos)
        self.assertRegex(corpo, r"Seção\u00a0\d\.\d")
        self.assertNotRegex(corpo, r"Seção\u00a0(?!\d)")


if __name__ == "__main__":
    unittest.main()
