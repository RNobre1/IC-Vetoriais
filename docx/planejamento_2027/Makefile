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
	$(PYTHON) gerar_docx.py --assinaturas

# Vide a observação sobre o Pages no Makefile de ../relatorio_final_pet.
pdf-entrega: docx
	for f in $(ENTREGA) $(ENTREGA)_assinaturas; do \
	  rm -f $$f.pdf; \
	  open -a Pages "$(CURDIR)/$$f.docx" && sleep 8; \
	  osascript -e "tell application \"Pages\" to export front document to (POSIX file \"$(CURDIR)/$$f.pdf\") as PDF" \
	    -e 'tell application "Pages" to close front document saving no'; \
	  pdfinfo $$f.pdf | grep '^Pages'; \
	done
