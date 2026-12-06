# Planejamento de 2027 no modelo do PET-IEG

Planejamento da continuação da IC em 2027: a replicação, no MacBook (Apple M4, ARM64, macOS), da sessão de medição de 2026, sob o mesmo protocolo. O escopo foi definido pelo Rafael em 06/12/2026.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # uma vez
make testar        # testes do conteúdo e do documento gerado
make docx          # gera Planejamento_PET_2027_RafaelNobre.docx
make pdf-entrega   # exporta o PDF pelo Pages e mostra o número de páginas
```

| Arquivo | Papel |
|---|---|
| `conteudo.py` | **Fonte única do texto.** Marcação em linha: `*texto*` em itálico; citações numéricas `[n]`, na ordem de `REFERENCIAS`. |
| `gerar_docx.py` | Preenche uma cópia do modelo com os estilos dele (`MDPI_*`). As referências são numeradas pelo próprio estilo, e o cronograma usa a tabela do modelo, com uma linha por etapa. |
| `test_gerar_docx.py` | Confere o limite de 50 a 200 palavras do resumo, que toda referência seja citada, que as etapas cubram o ano, as seções do modelo e que nada do texto de exemplo do modelo sobre. |
| `modelo/modelo_planejamento.docx` | Modelo oficial do PET. Não versionado, como o do relatório final; copie o arquivo para cá antes de gerar. |

Os números citados vêm do relatório final de 2026 (tag `relatorio-final`). Antes de mudar um deles, conferir no relatório.
