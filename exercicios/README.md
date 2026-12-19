# Exercícios dos módulos — Avaliação de Políticas Públicas com Dados (IDP, 2026)

Entregas parciais da disciplina, independentes do trabalho final.

**Professor:** Prof. Dr. Hélio Bomfim de Macêdo Filho
**Integrantes:** Bruno Aires de Sousa; Candice Maria Freire Trigueiro Escórcio; Lucas Dornelles Cherobim; Rafael Ayoroa Ramos

| Caderno | Exercício | Entrega |
|---|---|---|
| [`modulo01_dag`](modulo01_dag.ipynb) ([Colab](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/exercicios/modulo01_dag.ipynb)) | DAG do Programa Academia da Saúde: confundidores, mediadores e colisor, critério de backdoor e variáveis controladas | 4/12/2026 |
| [`modulo02_rct`](modulo02_rct.ipynb) ([Colab](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/exercicios/modulo02_rct.ipynb)) | PROGRESA: efeito sobre a série escolar, balanceamento do recorte e amostra para 90% de poder | 4/12/2026 |
| [`modulo03_pareamento`](modulo03_pareamento.ipynb) ([Colab](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/exercicios/modulo03_pareamento.ipynb)) | Bolsa Família: escores oficiais do IFPRI, IPW com gradient boosting com e sem calibração, love plots do pareamento e do IPW | 17/12/2026 |
| [`modulo04_did`](modulo04_did.ipynb) ([Colab](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/exercicios/modulo04_did.ipynb)) | Bolsa Família: DiD $T1$ vs $C1$ pela tabela 2 × 2 e por regressão, placebo $C1$ vs $C2$ e painel completo | 4/1/2027 |

## Como executar

Cada caderno é autossuficiente e roda do início ao fim no Colab ("Ambiente de execução > Executar tudo") ou
localmente, a partir desta pasta. Os dados vêm do
[repositório da disciplina](https://github.com/heliomacedofilho/idp_avaliacao_2026), fixado no commit de
14/11/2026, e são baixados pelo próprio caderno para `dados/` (fora do Git). Tabelas e figuras são gravadas em
`outputs/`. Toda operação aleatória usa a semente 42. Cada caderno leva menos de um minuto.

Bibliotecas: pandas, numpy, matplotlib, networkx, statsmodels, scikit-learn, linearmodels e requests. O caderno do
Módulo 04 instala o `linearmodels` quando ele não está disponível (caso do Colab).
