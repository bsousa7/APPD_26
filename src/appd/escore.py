"""Escore de propensão (Fase 5, Módulo 03).

Funções genéricas; as escolhas (modelo do escore, limites de suporte comum,
caliper) entram como parâmetros e são justificadas no caderno 02.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from appd import SEMENTE


# ------------------------------------------------------------------ covariáveis
def matriz_x(base: pd.DataFrame, continuas: list[str], categorica: str | None = "regiao") -> pd.DataFrame:
    """Covariáveis do escore: contínuas + indicadoras da categórica (sem a 1ª categoria)."""
    x = base[continuas].astype(float)
    if categorica:
        dummies = pd.get_dummies(base[categorica], prefix=categorica, drop_first=True, dtype=float)
        x = pd.concat([x, dummies], axis=1)
    return x


# ----------------------------------------------------------------------- modelos
def modelo_escore(nome: str, semente: int = SEMENTE):
    """'logit': regressão logística sem penalização (covariáveis padronizadas);
    'gb': gradient boosting calibrado por validação cruzada (isotônica)."""
    if nome == "logit":
        # C enorme = sem penalização (compatível com sklearn 1.6, do Colab, a 1.9)
        return make_pipeline(StandardScaler(), LogisticRegression(C=1e12, max_iter=5000))
    if nome == "gb":
        gb = GradientBoostingClassifier(random_state=semente)
        return CalibratedClassifierCV(gb, method="isotonic", cv=5)
    raise ValueError(f"modelo desconhecido: {nome}")


def avaliar_modelos(x: pd.DataFrame, t: pd.Series, modelos=("logit", "gb"),
                    semente: int = SEMENTE) -> tuple[pd.DataFrame, dict]:
    """AUC e Brier de cada modelo com probabilidades fora da amostra (5 folds).

    Devolve (tabela, {modelo: probabilidades fora da amostra}) — estas servem
    para a curva de calibração.
    """
    dobras = StratifiedKFold(n_splits=5, shuffle=True, random_state=semente)
    linhas, probs = [], {}
    for nome in modelos:
        p = cross_val_predict(modelo_escore(nome, semente), x, t, cv=dobras, method="predict_proba")[:, 1]
        probs[nome] = p
        linhas.append({"modelo": nome, "auc": roc_auc_score(t, p), "brier": brier_score_loss(t, p)})
    return pd.DataFrame(linhas), probs


def estimar_escore(x: pd.DataFrame, t: pd.Series, modelo: str = "logit",
                   semente: int = SEMENTE) -> np.ndarray:
    """Ajusta o modelo escolhido em toda a amostra e devolve o escore e(X)."""
    m = modelo_escore(modelo, semente).fit(x, t)
    return m.predict_proba(x)[:, 1]


# ------------------------------------------------------------------ suporte comum
def suporte_comum(e: np.ndarray, t: np.ndarray, limites: tuple[float, float] = (0.05, 0.95)) -> np.ndarray:
    """Máscara dos municípios dentro da sobreposição dos escores E dos limites.

    Sobreposição: [max(min tratados, min controles), min(max tratados, max controles)].
    """
    e, t = np.asarray(e), np.asarray(t)
    inf = max(e[t == 1].min(), e[t == 0].min(), limites[0])
    sup = min(e[t == 1].max(), e[t == 0].max(), limites[1])
    mascara = (e >= inf) & (e <= sup)
    if not (mascara & (t == 1)).any() or not (mascara & (t == 0)).any():
        raise ValueError(f"Sem suporte comum: nenhum tratado ou nenhum controle com escore em "
                         f"[{inf:.3f}, {sup:.3f}]. Rever covariáveis ou LIMITES_SUPORTE.")
    return mascara


# ------------------------------------------------------------------ estimadores
def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def parear(e: np.ndarray, t: np.ndarray, caliper_dp: float = 0.2, vizinhos: int = 1) -> dict:
    """Vizinhos mais próximos 1:k, com reposição, no logit do escore.

    Caliper = `caliper_dp` × desvio-padrão do logit do escore (Austin, 2011).
    Cada tratado recebe até `vizinhos` controles dentro do caliper; tratados sem
    nenhum controle dentro do caliper ficam de fora (contados em `sem_par`).
    Devolve:
    - tratados: índices dos tratados pareados;
    - pares: para cada tratado pareado, os índices dos seus controles;
    - controles: todos os controles usados (com repetição);
    - pesos: tratados pareados = 1; cada controle recebe 1/k_i por uso, onde k_i
      é o número de controles do tratado i (pesos de balanceamento ATT).
    """
    e, t = np.asarray(e), np.asarray(t)
    le = logit(e)
    caliper = caliper_dp * le.std(ddof=1)
    idx_t, idx_c = np.flatnonzero(t == 1), np.flatnonzero(t == 0)
    if len(idx_t) == 0 or len(idx_c) == 0:
        raise ValueError(f"Pareamento impossível: {len(idx_t)} tratados e {len(idx_c)} controles.")
    k = min(vizinhos, len(idx_c))
    busca = NearestNeighbors(n_neighbors=k).fit(le[idx_c].reshape(-1, 1))
    dist, pos = busca.kneighbors(le[idx_t].reshape(-1, 1))
    dentro = dist <= caliper
    ok = dentro.any(axis=1)
    pares = [idx_c[pos[i][dentro[i]]] for i in np.flatnonzero(ok)]
    tratados = idx_t[ok]
    pesos = np.zeros(len(e))
    pesos[tratados] = 1.0
    for grupo in pares:
        np.add.at(pesos, grupo, 1.0 / len(grupo))
    controles = np.concatenate(pares) if pares else np.array([], dtype=int)
    return {"tratados": tratados, "pares": pares, "controles": controles, "pesos": pesos,
            "caliper": caliper, "sem_par": int((~ok).sum())}


def att_pareamento(y: np.ndarray, e: np.ndarray, t: np.ndarray, caliper_dp: float = 0.2,
                   vizinhos: int = 1) -> float:
    """ATT por pareamento: média, entre tratados pareados, de Y_i menos a média
    de Y dos seus controles."""
    par = parear(e, t, caliper_dp, vizinhos)
    y = np.asarray(y, dtype=float)
    return float(np.mean([y[i] - y[c].mean() for i, c in zip(par["tratados"], par["pares"])]))


def pesos_ipw_att(e: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Pesos ATT: tratados = 1; controles = e / (1 − e)."""
    e, t = np.asarray(e, dtype=float), np.asarray(t)
    return np.where(t == 1, 1.0, e / (1 - e))


def att_ipw(y: np.ndarray, e: np.ndarray, t: np.ndarray) -> float:
    """ATT por IPW com pesos normalizados (estimador de Hájek)."""
    y, t = np.asarray(y, dtype=float), np.asarray(t)
    w = pesos_ipw_att(e, t)
    return float(y[t == 1].mean() - np.average(y[t == 0], weights=w[t == 0]))


def att_duplamente_robusto(y: np.ndarray, e: np.ndarray, t: np.ndarray, x: pd.DataFrame) -> float:
    """ATT duplamente robusto (AIPW): regressão do desfecho + pesos do escore.

    m0(X) = regressão linear de Y em X ajustada só nos controles (desfecho
    previsto sem tratamento). ATT = média nos tratados de [Y − m0(X)] menos a
    média ponderada (pesos e/(1−e), normalizados) nos controles de [Y − m0(X)].
    É consistente se o modelo do escore OU o do desfecho estiver correto.
    """
    y, t = np.asarray(y, dtype=float), np.asarray(t)
    xm = np.column_stack([np.ones(len(y)), np.asarray(x, dtype=float)])
    beta, *_ = np.linalg.lstsq(xm[t == 0], y[t == 0], rcond=None)
    residuo = y - xm @ beta
    w = pesos_ipw_att(e, t)
    return float(residuo[t == 1].mean() - np.average(residuo[t == 0], weights=w[t == 0]))


# --------------------------------------------------------------- balanceamento
def balanceamento(x: pd.DataFrame, t: np.ndarray, pesos: dict[str, np.ndarray | None]) -> pd.DataFrame:
    """SMD de cada covariável para cada esquema de pesos (None = sem pesos).

    O desvio-padrão do denominador é o da amostra original (sem pesos), para
    que os SMDs antes e depois sejam comparáveis.
    """
    t = np.asarray(t)
    linhas = []
    for col in x.columns:
        v = x[col].to_numpy(dtype=float)
        dp = np.sqrt((v[t == 1].var(ddof=1) + v[t == 0].var(ddof=1)) / 2)
        linha = {"covariavel": col}
        for nome, w in pesos.items():
            w = np.ones(len(v)) if w is None else np.asarray(w, dtype=float)
            m1 = np.average(v[t == 1], weights=w[t == 1])
            m0 = np.average(v[t == 0], weights=w[t == 0])
            linha[f"media_tratados_{nome}"] = m1
            linha[f"media_controles_{nome}"] = m0
            linha[f"smd_{nome}"] = (m1 - m0) / dp if dp > 0 else 0.0
        linhas.append(linha)
    return pd.DataFrame(linhas)


def pipeline_att(dados: pd.DataFrame, continuas: list[str], col_y: str = "delta_taxa",
                 col_t: str = "tratado", modelo: str = "logit",
                 limites: tuple[float, float] = (0.05, 0.95), caliper_dp: float = 0.2,
                 estimador: str = "pareamento", semente: int = SEMENTE, vizinhos: int = 1) -> float:
    """Procedimento completo numa amostra: escore -> suporte comum -> ATT.

    Usado no bootstrap: cada réplica reestima o escore, refaz o suporte comum e
    o estimador, de modo que o intervalo incorpora a incerteza do escore.
    """
    x = matriz_x(dados, continuas)
    t = dados[col_t].to_numpy()
    e = estimar_escore(x, dados[col_t], modelo, semente)
    m = suporte_comum(e, t, limites)
    y = dados[col_y].to_numpy(dtype=float)
    if estimador == "pareamento":
        return att_pareamento(y[m], e[m], t[m], caliper_dp, vizinhos)
    if estimador == "ipw":
        return att_ipw(y[m], e[m], t[m])
    if estimador == "dr":
        return att_duplamente_robusto(y[m], e[m], t[m], x[m])
    raise ValueError(estimador)
