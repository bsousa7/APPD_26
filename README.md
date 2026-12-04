# Programa Academia da Saúde e internações por doenças hipertensivas, AVC e diabetes nos municípios brasileiros, 2008–2024

Trabalho final da disciplina **Avaliação de Políticas Públicas com Dados** — Mestrado
Profissional em Administração Pública, Instituto Brasileiro de Ensino, Desenvolvimento e
Pesquisa (IDP), 2026.

**Professor:** Prof. Dr. Hélio Bomfim de Macêdo Filho
**Integrantes:** Bruno Aires de Sousa; Candice Maria Freire Trigueiro Escórcio; Lucas Dornelles Cherobim; Rafael Ayoroa Ramos

**Artigo:** [`artigo/main-artigo.pdf`](artigo/main-artigo.pdf)

## Pergunta e desenho

A implantação do primeiro polo do Programa Academia da Saúde reduziu as internações por
doenças hipertensivas (CID-10 I10–I15), doenças cerebrovasculares (I60–I69) e diabetes
(E10–E14) nos municípios que o adotaram?

| Elemento | Definição |
|---|---|
| Tratamento | primeiro estabelecimento do tipo 74 (Polo Academia da Saúde) no CNES do município, em dezembro de cada ano; coortes de adoção de 2013 a 2024 |
| Desfecho | internações por 10 mil habitantes, por município de residência (SIH/SUS, AIH normais) |
| Placebo | internações por apendicite (K35–K38) |
| Estimando | efeito médio do tratamento sobre os tratados (ATT) |
| Unidade e período | município × ano, 2008–2024 |
| Métodos | escore de propensão (pareamento 1:1 e 1:5, IPW, duplamente robusto) e diferenças-em-diferenças (estudo de eventos, TWFE, decomposição de Goodman-Bacon, Callaway & Sant'Anna) |
| Robustez | placebos de desfecho e de data, especificações alternativas e efeito mínimo detectável |

As decisões de desenho e de limpeza dos dados, com a evidência de cada uma, estão em
[`docs/decisoes.md`](docs/decisoes.md). A conferência da extração com o TabNet/DATASUS está
em [`docs/validacao/`](docs/validacao/).

## Dados

Todos os dados são baixados das fontes originais pelo código dos cadernos; nenhum arquivo
de dados foi criado ou editado à mão.

| Fonte | Uso | Acesso |
|---|---|---|
| CNES (DATASUS): estabelecimentos, incentivos, equipes e leitos | tratamento e covariáveis de 2010 | FTP do DATASUS, via PySUS |
| SIH/SUS (DATASUS): AIH reduzida | desfechos e placebo | FTP do DATASUS, via PySUS |
| IBGE: SIDRA (tabelas 6579, 5938 e 1378) e API de localidades | população, PIB, estrutura etária, lista de municípios | APIs do IBGE |

## Cadernos

| Caderno | Conteúdo | Saídas |
|---|---|---|
| [`00_teste_acesso`](notebooks/00_teste_acesso.ipynb) | teste de acesso às fontes e varredura nacional do tipo 74 no CNES | — |
| [`01_extracao`](notebooks/01_extracao.ipynb) | download, seleção, dicionários, construção e validação do painel município × ano | `data/processed/` |
| [`02_analise`](notebooks/02_analise.ipynb) | DAG, descritiva, escore de propensão, diferenças-em-diferenças, robustez, poder e síntese | `outputs/tabelas/`, `outputs/figuras/` |
| [`03_artigo`](notebooks/03_artigo.ipynb) | confere os resultados citados no artigo, compila o LaTeX e publica o PDF | `artigo/main-artigo.pdf` |

Os cadernos são executados nessa ordem. O `03_artigo` não acessa dados: lê apenas as
tabelas, figuras e números gravados pelo `02_analise` em `outputs/`.

## Exercícios dos módulos

Entregas parciais da disciplina, em [`exercicios/`](exercicios/). Cada caderno é autossuficiente: baixa os dados do
[repositório da disciplina](https://github.com/heliomacedofilho/idp_avaliacao_2026) (commit fixado) e grava tabelas e
figuras em `outputs/exercicios/`.

| Caderno | Exercício |
|---|---|
| [`modulo01_dag`](exercicios/modulo01_dag.ipynb) ([Colab](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/exercicios/modulo01_dag.ipynb)) | DAG do Programa Academia da Saúde, critério de backdoor e variáveis controladas |
| [`modulo02_rct`](exercicios/modulo02_rct.ipynb) ([Colab](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/exercicios/modulo02_rct.ipynb)) | PROGRESA: efeito sobre a série escolar, balanceamento e poder (90%) |
| [`modulo03_pareamento`](exercicios/modulo03_pareamento.ipynb) ([Colab](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/exercicios/modulo03_pareamento.ipynb)) | Bolsa Família: escores do IFPRI, IPW com gradient boosting e love plots |

## Como reproduzir

### Google Colab

Abra os cadernos pelos links abaixo, que carregam a versão atual do repositório:

- [01_extracao](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/notebooks/01_extracao.ipynb)
- [02_analise](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/notebooks/02_analise.ipynb)
- [03_artigo](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/notebooks/03_artigo.ipynb)
- [00_teste_acesso](https://colab.research.google.com/github/bsousa7/APPD_26/blob/claude/friendly-mayer-jzxwk1/notebooks/00_teste_acesso.ipynb) (opcional)

Em cada caderno, use "Ambiente de execução > Executar tudo". A primeira célula de código
clona este repositório na sessão e passa a trabalhar em `APPD_26/notebooks/`. A célula de
ambiente pede para montar o Google Drive: as bases ficam em `MyDrive/APPD_26_dados/processed`
e os resultados em `MyDrive/APPD_26_dados/outputs`, de modo que sobrevivem ao fim da sessão.

- **Instalação.** No Colab, os cadernos instalam só o que falta (`requirements-colab.txt`:
  PySUS, linearmodels, differences, sidrapy). Se a célula de instalação pedir para reiniciar
  a sessão (troca de versão do numpy), reinicie e execute tudo de novo desde a primeira
  célula de código. O aviso de conflito entre `holidays` e `python-dateutil` pode ser
  ignorado.
- **Extração.** O `01_extracao` tem um modo de teste (`MODO_TESTE = True`: Acre, 2014–2015,
  poucos minutos) e o modo completo (`MODO_TESTE = False`). O modo completo leva cerca de
  12 horas no Colab gratuito, com 3 UFs baixadas ao mesmo tempo. Cada parte (uma UF em um
  ano) é gravada no Drive assim que termina; se a sessão cair, uma nova execução baixa só
  as partes que faltam, e com todas as partes gravadas a execução leva cerca de 1 minuto.
- **Artigo.** O `03_artigo` instala o TeX Live pelo `apt` na primeira execução da sessão
  (alguns minutos) e grava o PDF em `MyDrive/APPD_26_dados/outputs/artigo/`.

### Ambiente local

Requer Python 3.11 a 3.13 e, para o artigo, TeX Live com `xelatex`, `biber`, `latexmk` e
as fontes TeX Gyre, além de uma versão do `biblatex-abnt` com a opção `accite` (o caderno
`03_artigo` instala a versão usada).

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/01_extracao.ipynb
```

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/02_analise.ipynb
```

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/03_artigo.ipynb
```

Testes das funções auxiliares:

```bash
python -m pytest tests -q
```

Toda operação aleatória usa a semente 42. As versões das bibliotecas estão fixadas em
`requirements.txt`.

## Estrutura do repositório

```
notebooks/        00_teste_acesso, 01_extracao, 02_analise, 03_artigo
exercicios/       exercícios dos módulos 01, 02 e 03
src/appd/         download, agregacao, armazenamento, analise, escore, did, estimacao
tests/            testes das funções auxiliares
data/raw/         vazio (os dados brutos são baixados e descartados pelo caderno 01)
data/processed/   bases agregadas e dicionários de variáveis (gerados pelo caderno 01; no Colab, no Drive)
outputs/          tabelas (.csv e .tex), figuras (.png) e números citados no artigo
artigo/           artigo em LaTeX (classe do IDP) e PDF
docs/             decisões, validação com o TabNet e registro de uso de IA
```

## Créditos e licença

O diretório `artigo/` deriva do [TemplateLatexIDP](https://github.com/alexlopespereira/TemplateLatexIDP)
(commit `717f75f`), sob a licença em `artigo/LICENSE`; a classe `idp.cls` não foi alterada.

## Uso de inteligência artificial

O trabalho seguiu a Política de Uso de Inteligência Artificial do IDP. A declaração de uso
está no artigo e nos cadernos; o registro das sessões, com prompts e saídas relevantes,
está em [`docs/ia/`](docs/ia/).
