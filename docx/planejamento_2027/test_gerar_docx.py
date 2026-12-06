"""Testes do planejamento de 2027 gerado no modelo do PET (`gerar_docx`)."""

import re
import tempfile
import unittest
from pathlib import Path

import docx

import conteudo
from gerar_docx import MODELO, gerar, palavras


class TestConteudo(unittest.TestCase):
    def test_resumo_dentro_do_limite_do_modelo(self):
        # Modelo: "um único parágrafo contendo de 50 a 200 palavras".
        self.assertTrue(50 <= palavras(conteudo.RESUMO) <= 200, palavras(conteudo.RESUMO))

    def test_toda_referencia_e_citada_e_toda_citacao_existe(self):
        texto = " ".join(t for _, blocos in conteudo.SECOES for _, t in blocos if t)
        citadas = {int(n) for grupo in re.findall(r"\[([\d,\s–-]+)\]", texto)
                   for n in re.findall(r"\d+", grupo)}
        self.assertEqual(citadas, set(range(1, len(conteudo.REFERENCIAS) + 1)))

    def test_etapas_cobrem_o_ano_sem_buracos(self):
        meses = sorted(m for _, ms in conteudo.ETAPAS for m in ms)
        self.assertEqual(meses, list(range(1, 13)))


@unittest.skipUnless(MODELO.exists(), f"modelo ausente: {MODELO}")
class TestPlanejamentoGerado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        saida = Path(cls.tmp.name) / "plano.docx"
        gerar(saida)
        cls.doc = docx.Document(saida)
        cls.textos = [p.text for p in cls.doc.paragraphs]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_cabecalho_titulo_autores(self):
        self.assertEqual(self.textos[0], conteudo.CABECALHO)
        self.assertEqual(self.textos[1], conteudo.TITULO)
        self.assertIn("Rafael Nobre de Souza", self.textos[2])
        self.assertTrue(any(t.startswith("Resumo: ") for t in self.textos))

    def test_secoes_do_modelo(self):
        titulos = [p.text for p in self.doc.paragraphs if p.style.name == "MDPI_2.1_heading1"]
        self.assertEqual(titulos, ["1. Descrição / Justificativa", "2. Objetivos",
                                   "3. Metodologia e Cronograma", "4. Resultados Esperados", "Referências"])

    def test_cronograma(self):
        tabela = self.doc.tables[0]
        self.assertEqual(len(tabela.rows), 1 + len(conteudo.ETAPAS))
        for k, (_, meses) in enumerate(conteudo.ETAPAS, start=1):
            celulas = [c.text for c in tabela.rows[k].cells]
            self.assertEqual(celulas[0], str(k))
            self.assertEqual([m for m in range(1, 13) if celulas[m] == "●"], sorted(meses))

    def test_nada_do_exemplo_do_modelo_sobra(self):
        corpo = "\n".join(self.textos)
        for resto in ("Nome do Orientando", "Aqui deve ser descrito", "Zobel", "Wazlawick", "– 2020",
                      "petiano@", "Descrever os resultados"):
            self.assertNotIn(resto, corpo)

    def test_referencias_numeradas_pelo_estilo(self):
        refs = [p.text for p in self.doc.paragraphs if p.style.name == "MDPI_7.1_References"]
        self.assertEqual(refs, [r.replace("*", "") for r in conteudo.REFERENCIAS])

    def test_sem_marcacao_de_italico_sobrando(self):
        corpo = "\n".join(self.textos)
        self.assertNotRegex(corpo, r"(^|[\s(])[_*]\S|\S[_*]($|[\s.,;:)])")

    def test_identificadores_com_sublinhado_preservados(self):
        corpo = "\n".join(self.textos)
        self.assertIn("ef_construction = 200", corpo)

    def test_listas_com_marcadores_nao_continuam_numeracao(self):
        estilos = {p.style.name for p in self.doc.paragraphs if p.text.startswith(("um protocolo", "Etapa 1"))}
        self.assertEqual(estilos, {"MDPI_3.8_bullet"})


if __name__ == "__main__":
    unittest.main()
