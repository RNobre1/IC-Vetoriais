# Relatório final da IC no modelo do PET-IEG, gerado a partir do relatório em LaTeX.
# Ambiente com python-docx: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
PYTHON ?= .venv/bin/python
ENTREGA := Relatorio_Final_PET_2026_RafaelNobre
# Data do cabeçalho "Relatório Final – DD/MM/AAAA"; vazio = hoje.
DATA ?=

.PHONY: tudo testar docx pdf-entrega

tudo: testar docx

testar:
	$(PYTHON) -m unittest -v test_latex_pet test_gerar_docx

# Lê ../relatorio_parcial (seções, gerado/, figuras/ e main.bbl): compile o
# relatório em LaTeX antes (make pdf lá) para a bibliografia estar atualizada.
docx:
	$(PYTHON) gerar_docx.py $(if $(DATA),--data $(DATA),)

# PDF exportado do próprio .docx pelo Pages. O Pages 14.2 no macOS 27 cai ao
# receber o arquivo por AppleScript ("open POSIX file"); abrir pelo Finder e
# exportar o documento da frente funciona.
pdf-entrega: docx
	rm -f $(ENTREGA).pdf
	open -a Pages "$(CURDIR)/$(ENTREGA).docx" && sleep 8
	osascript -e 'tell application "Pages" to export front document to (POSIX file "$(CURDIR)/$(ENTREGA).pdf") as PDF' \
	  -e 'tell application "Pages" to close front document saving no'
	@pdfinfo $(ENTREGA).pdf | grep '^Pages'
