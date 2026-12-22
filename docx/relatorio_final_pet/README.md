# Relatório final da IC no modelo do PET-IEG

O relatório final é escrito em LaTeX, em [`../relatorio_parcial/`](../relatorio_parcial/), e continua sendo a fonte única do texto. Este diretório gera, a partir dele, a versão `.docx` no modelo de relatório final do PET-IEG.

```bash
make testar                 # testes do conversor e do documento gerado
make docx DATA=06/12/2026   # gera Relatorio_Final_PET_2026_RafaelNobre.docx
make pdf-entrega            # exporta o PDF pelo Pages e mostra o número de páginas
```

Requisitos: `python-docx` num ambiente local (`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`), `pdftoppm` (Poppler) para converter as figuras e o Pages para o PDF. Antes de gerar, compile o relatório em LaTeX (`make pdf` em `../relatorio_parcial/`): o gerador lê a bibliografia de `main.bbl`.

## Como funciona

| Arquivo | Papel |
|---|---|
| `latex_pet.py` | Converte o subconjunto de LaTeX do relatório em blocos (títulos, parágrafos, itens, tabelas, figuras, códigos) e em trechos com estilo, resolvendo citações e referências cruzadas. Comando desconhecido gera erro, para que nada chegue ao documento como LaTeX cru. |
| `gerar_docx.py` | Distribui o conteúdo nas seções do modelo (`SECOES_PET`), numera tabelas, imagens, códigos e seções e preenche uma cópia do modelo, clonando os parágrafos-exemplo dele. |
| [`../autores_pet.py`](../autores_pet.py) | **Fonte única** de nome, afiliação e e-mail dos autores, usada também pelo planejamento de 2027. |
| `test_latex_pet.py`, `test_gerar_docx.py` | Testes do conversor e do documento final: seções na ordem do modelo, numeração das legendas, fonte abaixo de cada legenda, 20 referências e nenhum resto de LaTeX. |
| `modelo/modelo_relatorio_final.docx` | Modelo oficial do PET. **Não versionado:** o exemplo do modelo traz nomes e e-mails de terceiros. Copie o arquivo para cá antes de gerar. |

O modelo não usa estilos nomeados: cada parágrafo traz a formatação aplicada direto. Por isso o gerador clona os parágrafos do próprio modelo (cabeçalho, título, autores, afiliações, resumo, título de seção, corpo, item de lista, legenda, figura e fonte) em vez de criar estilos.

## Onde cada seção do LaTeX entra

| Seção do modelo | Conteúdo |
|---|---|
| Resumo | primeiro parágrafo de `01-resumo.tex` |
| 1. Descrição / Justificativa | `02-introducao.tex` e `04-fundamentacao.tex`, como subseções |
| 2. Objetivos | `03-objetivos.tex` |
| 3. Desenvolvimento | `08-cronograma.tex` e a subseção "Configuração do ambiente experimental" de `06-resultados.tex` |
| 4. Metodologia | `05-metodologia.tex` |
| 5. Resultados | `06-resultados.tex`, sem a subseção acima |
| 6. Considerações Finais | `07-consideracoes.tex` |
| Referências | `main.bbl`, na ordem e no formato ABNT do abnTeX2 |
| Apêndices A e B | `09-apendice.tex` |

## Decisões

- **Referências e Apêndices** não existem no modelo e foram incluídos por decisão do Rafael (06/12/2026), porque o texto cita 20 trabalhos e remete a dois apêndices.
- **Palavras-chave** ficam de fora: o modelo não tem esse campo.
- **Figuras se chamam "Imagem"** e todas as legendas seguem o formato do modelo, "Imagem 01 - …" acima e "Fonte: …" abaixo. Tabelas e códigos seguem o mesmo formato ("Tabela 01", "Código 01").
- **Data do cabeçalho:** `DATA=DD/MM/AAAA`; sem ela, a data do dia.

**Não editar o `.docx` gerado à mão.** Texto muda no LaTeX, e só ali; a edição manual se perde na próxima geração (vide `vault/lições/2026-08-16-fork-silencioso-do-relatorio.md`).
