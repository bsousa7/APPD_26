# Registro de uso de IA (Política de Uso de IA do IDP, arts. 9º e 10)

Uma linha por etapa do trabalho em que houve uso substantivo de IA. Este registro é a base da
declaração de uso de IA que consta no artigo e nos cabeçalhos dos cadernos. Todas as interações
ocorreram em uma sessão do Claude Code na nuvem (claude.ai/code); os prompts e as saídas relevantes
dessa sessão foram guardados pelos autores e podem ser apresentados se solicitados (art. 10, § 2º).
As decisões de desenho e de limpeza dos dados, com a evidência de cada uma, estão em
[`docs/decisoes.md`](../decisoes.md).

| Data | Ferramenta / modelo | Etapa | Propósito | O que foi aceito, alterado ou rejeitado |
|---|---|---|---|---|
| 22/11/2026 | Claude Code / Claude Opus 5.5 | Estrutura, DAG e funções de acesso | Criar a estrutura do repositório, os esqueletos dos cadernos e do artigo, o código do DAG e as funções de download (PySUS, SIDRA) e de agregação | Aceito após leitura e testes (`tests/`). Alterado: coortes a partir de 2013, depois de constatado o recadastramento de academias no CNES em 2011; leitura do CNES-IN por `SGRUPHAB` e vigência, conforme o layout observado |
| 22 a 24/11/2026 | Claude Code / Claude Opus 5.5 | Extração e base analítica | Extração completa com retomada e Google Drive; correções de acesso simultâneo ao PySUS; unificação dos códigos do Distrito Federal; conferência das contagens com o TabNet; base analítica e estatísticas descritivas | Aceito após a execução completa no Colab e a conferência com o TabNet (`docs/validacao/`). Rejeitado: uso do incentivo de custeio como definição de tratamento, por cobrir só cerca de 5% dos polos |
| 02/12/2026 | Claude Code / Claude Opus 5.5 | Métodos causais e robustez | Escore de propensão (logit e gradient boosting calibrado, pareamento 1:1 e 1:5, IPW, AIPW); TWFE, estudo de eventos, Goodman-Bacon e Callaway & Sant'Anna; placebos, especificações alternativas, efeito mínimo detectável e síntese | Aceito com os parâmetros escolhidos pelos autores (decisões A a G em `docs/decisoes.md`). Alterado: placebo de apendicite repetido com covariáveis de 2010. Rejeitado: especificação R6 (mortalidade do SIM), não realizada |
| 02 a 03/12/2026 | Claude Code / Claude Opus 5.5 | Artigo | Estrutura LaTeX na classe do IDP, tabelas e números lidos das saídas do caderno 02 (`numeros.tex`), caderno 03 de compilação, revisão de forma e integração dos textos dos autores | Aceito. Rejeitado: referências sugeridas em revisão externa que não tratavam do que o texto afirmava e dados bibliográficos que não puderam ser conferidos na fonte |
| 29/12/2026 | Claude Code / Claude Opus 5.5 | Revisão final da entrega | Conferência da entrega com as orientações do professor; apoio à redação da descrição dos resultados e das estatísticas descritivas; conferência de referências pelo DOI (Crossref) e inclusão das que sustentam as afirmações do texto; ajuste de margens e da extensão do artigo; registro das fontes e datas de acesso no caderno 01 | Aceito após revisão dos autores. Figuras e tabelas cujos números constam do texto foram movidas para o Apêndice B para respeitar o limite de 15 páginas |
