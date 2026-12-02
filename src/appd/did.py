"""Diferenças-em-diferenças (Fase 6, Módulo 04).

- twfe: efeitos fixos de município e ano, erros clusterizados por município;
- estudo_eventos_twfe: leads e lags relativos ao 1º polo (t = −1 omitido) e
  teste conjunto das pré-tendências;
- decomposicao_bacon: Goodman-Bacon (2021) para painel balanceado sem
  covariáveis; a soma ponderada das comparações 2×2 reproduz o TWFE;
- callaway_santanna: ATT(g,t) do pacote `differences` e agregações.

Convenções: coluna `cod6` (município), `ano`, `g` (coorte; 0 = nunca tratado)
e `D` (tratamento absorvente).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


# ------------------------------------------------------------------------ TWFE
def twfe(painel: pd.DataFrame, col_y: str, col_d: str = "D", col_peso: str | None = None) -> dict:
    """TWFE: y_it = α_i + λ_t + β·D_it + ε_it, erros clusterizados por município."""
    from linearmodels.panel import PanelOLS

    dados = painel.set_index(["cod6", "ano"])
    pesos = dados[col_peso] if col_peso else None
    modelo = PanelOLS(dados[col_y], dados[[col_d]], entity_effects=True, time_effects=True,
                      weights=pesos)
    r = modelo.fit(cov_type="clustered", cluster_entity=True)
    ic = r.conf_int().loc[col_d]
    return {"estimativa": float(r.params[col_d]), "ep": float(r.std_errors[col_d]),
            "ic_inf": float(ic["lower"]), "ic_sup": float(ic["upper"]),
            "n_obs": int(r.nobs), "n_municipios": int(dados.index.get_level_values(0).nunique())}


def estudo_eventos_twfe(painel: pd.DataFrame, col_y: str, janela: tuple[int, int] = (-4, 6)) -> dict:
    """Estudo de eventos por TWFE com dummies de tempo relativo ao 1º polo.

    Tempos relativos fora da janela são agrupados nas pontas (≤ início−1 e
    ≥ fim+1) e estimados, mas não reportados; t = −1 é a referência.
    Nunca tratados têm todas as dummies iguais a zero.
    Devolve {"coeficientes": DataFrame(k, estimativa, ep, ic_inf, ic_sup),
             "teste_pre": {"estatistica", "gl", "p_valor"}} — teste de Wald conjunto
    de que os coeficientes pré (k ≤ −2 na janela) são zero.
    """
    from linearmodels.panel import PanelOLS

    ini, fim = janela
    p = painel.copy()
    rel = np.where(p["g"] > 0, p["ano"] - p["g"], np.nan)
    rel = np.clip(rel, ini - 1, fim + 1)
    nomes = {}
    for k in range(ini - 1, fim + 2):
        if k == -1:
            continue
        nome = f"k_{'m' if k < 0 else 'p'}{abs(k)}"
        p[nome] = (rel == k).astype(float)
        nomes[nome] = k
    dados = p.set_index(["cod6", "ano"])
    r = PanelOLS(dados[col_y], dados[list(nomes)], entity_effects=True,
                 time_effects=True).fit(cov_type="clustered", cluster_entity=True)
    ic = r.conf_int()
    coef = pd.DataFrame({"k": [nomes[n] for n in nomes], "estimativa": r.params[list(nomes)].values,
                         "ep": r.std_errors[list(nomes)].values,
                         "ic_inf": ic.loc[list(nomes), "lower"].values,
                         "ic_sup": ic.loc[list(nomes), "upper"].values})
    coef = coef.loc[coef["k"].between(ini, fim)]
    coef = pd.concat([coef, pd.DataFrame([{"k": -1, "estimativa": 0.0, "ep": 0.0,
                                           "ic_inf": 0.0, "ic_sup": 0.0}])]).sort_values("k")
    pre = [n for n, k in nomes.items() if ini <= k <= -2]
    restricao = np.zeros((len(pre), len(nomes)))
    for linha, n in enumerate(pre):
        restricao[linha, list(nomes).index(n)] = 1.0
    w = r.wald_test(restriction=restricao, value=np.zeros(len(pre)))
    return {"coeficientes": coef.reset_index(drop=True),
            "teste_pre": {"estatistica": float(w.stat), "gl": int(w.df), "p_valor": float(w.pval)}}


# -------------------------------------------------------------- Goodman-Bacon
def _media(painel, col_y, unidades, anos):
    sel = painel["cod6"].isin(unidades) & painel["ano"].isin(anos)
    return painel.loc[sel, col_y].mean()


def decomposicao_bacon(painel: pd.DataFrame, col_y: str) -> pd.DataFrame:
    """Decomposição de Goodman-Bacon (2021) do TWFE em comparações 2×2.

    Para painel balanceado, sem covariáveis e sem pesos, com grupos de
    adoção (g > 0) e nunca tratados (g = 0). Tipos de comparação:
    - "Tratado × nunca tratado";
    - "Precoce × tardio (tardio como controle)";
    - "Tardio × precoce (precoce como controle)" — a comparação problemática
      quando os efeitos variam no tempo.
    Devolve uma linha por comparação: tipo, tratado, controle, estimativa, peso
    (pesos somam 1). Σ peso × estimativa = coeficiente do TWFE.
    """
    anos = np.sort(painel["ano"].unique())
    n_t = len(anos)
    por_coorte = painel.drop_duplicates("cod6").groupby("g")["cod6"].apply(list)
    n_total = sum(len(v) for v in por_coorte)
    n = {g: len(v) / n_total for g, v in por_coorte.items()}
    dbar = {g: (anos >= g).mean() for g in por_coorte.index if g > 0}
    coortes = sorted(dbar)
    linhas = []

    if 0 in por_coorte.index:
        u = por_coorte[0]
        for k in coortes:
            pre, pos = anos[anos < k], anos[anos >= k]
            beta = ((_media(painel, col_y, por_coorte[k], pos) - _media(painel, col_y, por_coorte[k], pre))
                    - (_media(painel, col_y, u, pos) - _media(painel, col_y, u, pre)))
            nku = n[k] / (n[k] + n[0])
            peso = (n[k] + n[0]) ** 2 * nku * (1 - nku) * dbar[k] * (1 - dbar[k])
            linhas.append({"tipo": "Tratado × nunca tratado", "tratado": k, "controle": 0,
                           "estimativa": beta, "peso": peso})

    for i, k in enumerate(coortes):
        for l in coortes[i + 1:]:
            pre, meio, pos = anos[anos < k], anos[(anos >= k) & (anos < l)], anos[anos >= l]
            nkl = n[k] / (n[k] + n[l])
            dk, dl = dbar[k], dbar[l]
            beta_k = ((_media(painel, col_y, por_coorte[k], meio) - _media(painel, col_y, por_coorte[k], pre))
                      - (_media(painel, col_y, por_coorte[l], meio) - _media(painel, col_y, por_coorte[l], pre)))
            peso_k = (((n[k] + n[l]) * (1 - dl)) ** 2 * nkl * (1 - nkl)
                      * ((dk - dl) / (1 - dl)) * ((1 - dk) / (1 - dl)))
            linhas.append({"tipo": "Precoce × tardio (tardio como controle)", "tratado": k, "controle": l,
                           "estimativa": beta_k, "peso": peso_k})
            beta_l = ((_media(painel, col_y, por_coorte[l], pos) - _media(painel, col_y, por_coorte[l], meio))
                      - (_media(painel, col_y, por_coorte[k], pos) - _media(painel, col_y, por_coorte[k], meio)))
            peso_l = (((n[k] + n[l]) * dk) ** 2 * nkl * (1 - nkl) * (dl / dk) * ((dk - dl) / dk))
            linhas.append({"tipo": "Tardio × precoce (precoce como controle)", "tratado": l, "controle": k,
                           "estimativa": beta_l, "peso": peso_l})
    saida = pd.DataFrame(linhas)
    saida["peso"] = saida["peso"] / saida["peso"].sum()
    return saida


def twfe_por_demeaning(painel: pd.DataFrame, col_y: str, col_d: str = "D") -> float:
    """Coeficiente do TWFE por dupla diferenciação (painel balanceado, sem pesos).

    Serve para conferir a decomposição de Goodman-Bacon sem depender de
    pacotes externos.
    """
    p = painel[["cod6", "ano", col_y, col_d]].copy()
    for c in (col_y, col_d):
        p[c + "_dd"] = (p[c] - p.groupby("cod6")[c].transform("mean")
                        - p.groupby("ano")[c].transform("mean") + p[c].mean())
    return float((p[col_d + "_dd"] * p[col_y + "_dd"]).sum() / (p[col_d + "_dd"] ** 2).sum())


# --------------------------------------------------------- Callaway & Sant'Anna
def _achatar(agregado: pd.DataFrame) -> pd.DataFrame:
    """Converte a saída do `differences` (colunas em vários níveis) em colunas simples."""
    ultimo = agregado.columns.get_level_values(-1)
    saida = pd.DataFrame(index=agregado.index)
    for origem, destino in [("ATT", "estimativa"), ("std_error", "ep"), ("lower", "ic_inf"), ("upper", "ic_sup")]:
        saida[destino] = agregado.iloc[:, list(ultimo).index(origem)].astype(float).values
    return saida


def callaway_santanna(painel: pd.DataFrame, col_y: str, grupo_controle: str = "never_treated",
                      col_peso: str | None = None, base_period: str = "varying",
                      covariaveis: list[str] | None = None) -> dict:
    """ATT(g,t) de Callaway & Sant'Anna (2021) e as agregações simples, por evento e por coorte.

    `grupo_controle`: "never_treated" (análise principal) ou "not_yet_treated".
    `covariaveis`: colunas fixas no tempo (medidas antes do tratamento); com elas,
    tendências paralelas condicionais e estimador duplamente robusto (`est_method="dr"`).
    Sem elas, tendências paralelas incondicionais.
    Erros-padrão analíticos (funções de influência), no nível do município.
    """
    from differences import ATTgt

    covariaveis = list(covariaveis or [])
    colunas = ["cod6", "ano", "g", col_y] + ([col_peso] if col_peso else []) + covariaveis
    dados = painel[colunas].copy()
    if covariaveis:
        assert dados[covariaveis].notna().all().all(), "covariáveis com faltantes"
        assert (dados.groupby("cod6")[covariaveis].nunique() <= 1).all().all(), \
            "covariáveis devem ser fixas no tempo"
    dados["g"] = dados["g"].where(dados["g"] > 0, np.nan)
    dados["cod6"] = dados["cod6"].astype("category").cat.codes  # entidade numérica
    att = ATTgt(data=dados.set_index(["cod6", "ano"]), cohort_column="g", base_period=base_period)
    formula = f"{col_y} ~ {' + '.join(covariaveis)}" if covariaveis else col_y
    extra = {"est_method": "dr"} if covariaveis else {}
    att.fit(formula=formula, control_group=grupo_controle, weights_column=col_peso,
            progress_bar=False, **extra)
    simples = _achatar(att.aggregate("simple"))
    return {"simples": {k: float(v) for k, v in simples.iloc[0].items()},
            "evento": _achatar(att.aggregate("event")).rename_axis("k").reset_index(),
            "coorte": _achatar(att.aggregate("cohort")).rename_axis("coorte").reset_index(),
            "modelo": att}
