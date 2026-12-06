# Planejamento de 2027 no modelo de planejamento do PET-IEG.
# Ambiente com python-docx: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
PYTHON ?= .venv/bin/python
ENTREGA := Planejamento_PET_2027_RafaelNobre

.PHONY: tudo testar docx pdf-entrega

tudo: testar docx

testar:
	$(PYTHON) -m unittest -v test_gerar_docx

docx:
	$(PYTHON) gerar_docx.py

# Vide a observação sobre o Pages no Makefile de ../relatorio_final_pet.
pdf-entrega: docx
	rm -f $(ENTREGA).pdf
	open -a Pages "$(CURDIR)/$(ENTREGA).docx" && sleep 8
	osascript -e 'tell application "Pages" to export front document to (POSIX file "$(CURDIR)/$(ENTREGA).pdf") as PDF' \
	  -e 'tell application "Pages" to close front document saving no'
	@pdfinfo $(ENTREGA).pdf | grep '^Pages'
