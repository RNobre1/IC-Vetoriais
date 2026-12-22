"""Fonte única do texto do planejamento de 2027 (modelo de planejamento do PET-IEG).

O `.docx` é gerado por `gerar_docx.py` a partir daqui. Texto muda aqui e em
nenhum outro lugar.

Escopo, por decisão do Rafael (06/12/2026): só a replicação no MacBook do
estudo de 2026, sob o mesmo protocolo. Os números citados vêm do relatório
final de 2026 (`../relatorio_parcial/`, tag `relatorio-final`).

Marcação em linha: *texto* em itálico. Citações numéricas [n], na ordem de
REFERENCIAS, como no modelo.
"""

CABECALHO = "Planejamento de Atividade – 2027"

TITULO = (
    "Replicação em Arquitetura ARM64 do Estudo Comparativo entre pgvector "
    "e Bancos de Dados Vetoriais Especializados"
)

AUTORES = [
    ("Rafael Nobre de Souza", "Bacharelado em Ciência da Computação/PET-IEG; rafael.ns@discente.ufopa.edu.br"),
    ("Celson Pantoja Lima", "Programa de Computação, IEG/UFOPA; celson.lima@ufopa.edu.br"),
]

# Versão para assinatura: um campo por autor, na mesma ordem de AUTORES.
PAPEIS = ("Discente PET-IEG", "Orientador")
ASSINATURAS = [(nome, papel) for (nome, _), papel in zip(AUTORES, PAPEIS, strict=True)]

RESUMO = (
    "Em 2026, este projeto comparou o PostgreSQL com a extensão pgvector a dois bancos vetoriais "
    "especializados, Qdrant e Weaviate, em busca semântica sobre 100 mil, 500 mil e 1 milhão de vetores, "
    "num *notebook* x86-64 com Linux. Todos os resultados vieram dessa única máquina. A ordem de velocidade "
    "entre os sistemas, o custo de construir o índice e a memória de cada um podem mudar em outra arquitetura. "
    "Este plano propõe repetir a sessão completa de medição em um MacBook Air com processador Apple M4 "
    "(ARM64) e macOS, sob o mesmo protocolo, com os mesmos dados, consultas e parâmetros, e comparar as duas "
    "máquinas. Como no macOS os contêineres rodam numa máquina virtual e o MacBook Air não tem ventoinha, o "
    "protocolo será adaptado para controlar a memória dessa máquina virtual e registrar o estado térmico. "
    "O resultado é uma segunda sessão completa, publicada no mesmo repositório, e uma análise de quais "
    "conclusões de 2026 se mantêm em ARM64."
)

# Meses de 1 (janeiro) a 12 (dezembro).
ETAPAS = [
    ("Preparação do ambiente no MacBook: imagens ARM64 das mesmas versões dos três sistemas, memória da "
     "máquina virtual do Docker e conferência dos *embeddings* e da busca exata de referência.", [1, 2]),
    ("Adaptação do protocolo e ensaios: registro do estado térmico e da memória, critérios fixados antes "
     "da sessão e ensaio completo em carga reduzida.", [3, 4]),
    ("Sessão completa de medição no MacBook (Cenários A, B e C nas três escalas) e verificação do "
     "hospedeiro. Esta etapa fecha com o relatório parcial.", [5, 6]),
    ("Análise comparativa entre as duas máquinas, com tabelas e figuras geradas a partir dos dados.",
     [7, 8, 9]),
    ("Redação do relatório final, atualização do repositório e divulgação dos resultados.", [10, 11, 12]),
]

# Cada seção: lista de (tipo, texto). Tipos: "p" (parágrafo), "item" (lista),
# "apos_lista" (parágrafo logo depois de uma lista), "etapas" (lista das etapas)
# e "cronograma" (tabela), os dois últimos sem texto.
SECOES = [
    ("1. Descrição / Justificativa", [
        ("p", "Em 2026, este projeto mediu o desempenho de um banco relacional com extensão vetorial, o "
              "PostgreSQL com pgvector, e de dois bancos vetoriais especializados, Qdrant e Weaviate, em três "
              "cenários de busca semântica: busca pura, busca com filtro de metadados e busca sob inserção "
              "concorrente [1]. Os três sistemas usaram o mesmo índice HNSW [2], com os mesmos parâmetros, sobre "
              "*embeddings* de 100 mil, 500 mil e 1 milhão de passagens do MS MARCO, e as curvas de *recall* por "
              "consultas por segundo seguiram a metodologia dos ANN-Benchmarks [3]. Com *recall* de 0,99, o "
              "Weaviate foi o mais rápido nas três escalas; o pgvector ficou em segundo em 100 mil vetores e em "
              "último a partir de 500 mil, e em 1 milhão levou 69,5 minutos para construir o índice, contra 5 a "
              "7 minutos dos especializados."),
        ("p", "Todos esses números vieram de uma única máquina, um *notebook* com processador Intel x86-64, "
              "16 GiB de memória e Linux, medido com a frequência da CPU fixa. Medidas de desempenho dependem do "
              "conjunto de instruções, da hierarquia de memória e do número e do tipo de núcleos do processador. "
              "Uma conclusão como a de que o pgvector passa a último a partir de 500 mil vetores pode ser "
              "propriedade dos sistemas ou só daquela máquina, e o relatório de 2026 deixou essa verificação "
              "como trabalho futuro [1]."),
        ("p", "Este plano faz essa verificação na máquina de trabalho do projeto, um MacBook Air com processador "
              "Apple M4, de arquitetura ARM64, com 16 GB de memória e dez núcleos (quatro de desempenho e seis "
              "de eficiência), e macOS. Processadores ARM64 são hoje comuns em *notebooks* e em servidores, o que "
              "torna a pergunta útil para quem escolhe um banco vetorial. O custo da replicação é menor que o do "
              "estudo original: o código de medição, o roteiro da sessão e a geração automática das tabelas já "
              "existem e foram testados em 2026."),
        ("p", "Duas diferenças do novo hospedeiro precisam de tratamento próprio. No macOS, o Docker roda os "
              "contêineres dentro de uma máquina virtual, com efeito sobre a memória e a entrada e saída, e essa "
              "camada passa a fazer parte do que se mede. E o MacBook Air não tem ventoinha: sob carga longa, o "
              "processador reduz a frequência para controlar a temperatura, e o macOS não permite fixar a "
              "frequência como foi feito no Linux. A replicação só é comparável se essas duas condições forem "
              "controladas, ou ao menos registradas, bloco a bloco."),
    ]),
    ("2. Objetivos", [
        ("p", "Objetivo geral: verificar quais conclusões do estudo de 2026 se mantêm quando a mesma sessão de "
              "medição é repetida em um computador ARM64 com macOS."),
        ("p", "Objetivos específicos, como subprodutos da atividade:"),
        ("item", "um protocolo de medição adaptado ao macOS, que controle a memória da máquina virtual dos "
                 "contêineres e registre o estado térmico do processador a cada bloco;"),
        ("item", "uma sessão completa de medição no MacBook, com os Cenários A, B e C nas escalas de 100 mil, "
                 "500 mil e 1 milhão de vetores, publicada no repositório do projeto;"),
        ("item", "uma comparação entre as duas máquinas que separe o que se reproduz, como o *recall*, do que "
                 "muda com o hardware, como latência, consultas por segundo, tempo de construção do índice e "
                 "memória;"),
        ("item", "recomendações sobre quando os resultados de 2026 valem para outro hardware."),
    ]),
    ("3. Metodologia e Cronograma", [
        ("p", "A replicação segue o protocolo de 2026 sem mudar nenhum parâmetro do experimento [1]: as mesmas "
              "versões dos três sistemas, agora em imagens ARM64; o mesmo índice HNSW, com M = 16 e "
              "ef_construction = 200; os mesmos *embeddings* e as mesmas 1.000 consultas por escala; e o mesmo "
              "roteiro de sessão, com cinco repetições no Cenário A, uma passagem no Cenário B e o Cenário C em "
              "1 milhão de vetores."),
        ("p", "A memória é o primeiro ponto a resolver. A máquina virtual do Docker tem hoje 8 GB, e o contêiner "
              "do Weaviate chegou a 7,4 GiB em 1 milhão de vetores na sessão de 2026. A máquina virtual vai "
              "precisar de mais memória, dentro dos 16 GB do MacBook, que também precisam acomodar o macOS e o "
              "cliente de medição. Um ensaio em carga reduzida antes da sessão vai dizer se a escala de 1 milhão "
              "cabe; se não couber, a sessão fica em 100 mil e 500 mil vetores, e a limitação é declarada."),
        ("p", "O segundo ponto é a temperatura. Sem ter como fixar a frequência, a sessão vai registrar o "
              "estado térmico e uma sonda fixa de CPU no início e no fim de cada bloco, com pausa para o processador "
              "esfriar entre blocos, e um critério fixado antes da sessão vai definir quando um bloco é refeito. "
              "Na comparação, o *recall* será lido diretamente entre as máquinas, e a velocidade só em termos "
              "relativos, dentro de cada uma, porque os valores absolutos de arquiteturas diferentes não são "
              "comparáveis."),
        ("apos_lista", "O cronograma distribui a atividade em cinco etapas:"),
        ("etapas", None),
        ("cronograma", None),
    ]),
    ("4. Resultados Esperados", [
        ("item", "uma segunda sessão completa de medição, em ARM64, publicada com o código e os dados no "
                 "repositório do projeto, ao lado da sessão de 2026;"),
        ("item", "uma comparação entre as duas máquinas que diga quais conclusões de 2026 se mantêm: a qualidade "
                 "das respostas sob filtro, a ordem de velocidade no ponto de *recall* 0,99, o custo de construir o "
                 "índice e a memória exigida por sistema;"),
        ("item", "um protocolo de medição para macOS, documentado no repositório, com o controle de memória e o "
                 "registro térmico;"),
        ("item", "o relatório final de 2027 e a submissão de um trabalho com os resultados a um evento acadêmico, "
                 "como a Jornada Acadêmica da UFOPA."),
    ]),
]

REFERENCIAS = [
    "Souza, R.N. *Comparação de Desempenho de Soluções de Bancos de Dados Vetoriais para Busca Semântica: uma "
    "análise entre pgvector e Bancos de Dados Especializados*. Relatório Final de Iniciação Científica; "
    "UFOPA/IEG: Santarém, Brasil, 2026. Disponível em: https://github.com/RNobre1/IC-Vetoriais.",
    "Malkov, Y.A.; Yashunin, D.A. Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical "
    "Navigable Small World Graphs. *IEEE Transactions on Pattern Analysis and Machine Intelligence* 2018.",
    "Aumüller, M.; Bernhardsson, E.; Faithfull, A. ANN-Benchmarks: A Benchmarking Tool for Approximate Nearest "
    "Neighbor Algorithms. *Information Systems* 2020, 87, 101374.",
]
