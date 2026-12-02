"""Testes do escore de propensão com dados simulados de efeito conhecido."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from appd.escore import (  # noqa: E402
    att_ipw,
    att_pareamento,
    avaliar_modelos,
    balanceamento,
    estimar_escore,
    matriz_x,
    parear,
    pesos_ipw_att,
    suporte_comum,
)


def _simular(n=3000, efeito=2.0, semente=42):
    """Seleção em X (confundimento) e efeito constante: o ingênuo é viesado."""
    rng = np.random.default_rng(semente)
    x1, x2 = rng.normal(size=n), rng.normal(size=n)
    regiao = rng.choice(["Norte", "Sul", "Sudeste"], size=n)
    p = 1 / (1 + np.exp(-(-1.0 + 0.8 * x1 - 0.5 * x2 + 0.4 * (regiao == "Sul"))))
    t = rng.binomial(1, p)
    y = efeito * t + 3.0 * x1 + 1.5 * x2 + rng.normal(size=n)
    return pd.DataFrame({"x1": x1, "x2": x2, "regiao": regiao, "t": t, "y": y})


def test_recupera_efeito_e_balanceia():
    d = _simular()
    x = matriz_x(d, ["x1", "x2"])
    assert list(x.columns) == ["x1", "x2", "regiao_Sudeste", "regiao_Sul"]
    t, y = d["t"].to_numpy(), d["y"].to_numpy()
    ingenuo = y[t == 1].mean() - y[t == 0].mean()
    e = estimar_escore(x, d["t"], "logit")
    m = suporte_comum(e, t, (0.05, 0.95))
    assert 0.8 < m.mean() <= 1.0
    att_m = att_pareamento(y[m], e[m], t[m])
    att_w = att_ipw(y[m], e[m], t[m])
    assert abs(ingenuo - 2.0) > 1.0                      # confundimento forte
    assert abs(att_m - 2.0) < 0.35 and abs(att_w - 2.0) < 0.35
    par = parear(e[m], t[m])
    bal = balanceamento(x[m], t[m], {"antes": None, "pareamento": par["pesos"],
                                     "ipw": pesos_ipw_att(e[m], t[m])})
    assert bal["smd_antes"].abs().max() > 0.3
    assert bal["smd_pareamento"].abs().max() < 0.1 and bal["smd_ipw"].abs().max() < 0.1


def test_avaliacao_e_pareamento():
    d = _simular(n=1500)
    x = matriz_x(d, ["x1", "x2"])
    tab, probs = avaliar_modelos(x, d["t"])
    assert set(tab["modelo"]) == {"logit", "gb"} and (tab["auc"] > 0.6).all()
    assert len(probs["logit"]) == len(d)
    e = estimar_escore(x, d["t"], "logit")
    par = parear(e, d["t"].to_numpy(), caliper_dp=0.0001)  # caliper minúsculo: muitos sem par
    assert par["sem_par"] > 0
    assert par["pesos"][d["t"].to_numpy() == 1].sum() == len(par["tratados"])
    assert par["pesos"][d["t"].to_numpy() == 0].sum() == len(par["controles"])


def test_pipeline_e_bootstrap():
    from appd.escore import pipeline_att
    from appd.estimacao import bootstrap

    d = _simular(n=1500).rename(columns={"t": "tratado", "y": "delta_taxa"})
    r = bootstrap(d, lambda b: pipeline_att(b, ["x1", "x2"], estimador="ipw"), n_reps=50)
    assert r["ic_inf"] < 2.0 < r["ic_sup"] and r["ep"] > 0


def test_sem_suporte_comum_avisa():
    import pytest

    e = np.array([0.01, 0.02, 0.97, 0.98])
    t = np.array([0, 0, 1, 1])
    with pytest.raises(ValueError, match="Sem suporte comum"):
        suporte_comum(e, t)


def test_pareamento_k5_e_duplamente_robusto():
    from appd.escore import att_duplamente_robusto, pipeline_att

    d = _simular(n=3000)
    x = matriz_x(d, ["x1", "x2"])
    t, y = d["t"].to_numpy(), d["y"].to_numpy()
    e = estimar_escore(x, d["t"], "logit")
    par5 = parear(e, t, vizinhos=5)
    assert max(len(p) for p in par5["pares"]) == 5
    # pesos ATT: soma dos pesos dos controles = número de tratados pareados
    assert np.isclose(par5["pesos"][t == 0].sum(), len(par5["tratados"]))
    assert abs(att_pareamento(y, e, t, vizinhos=5) - 2.0) < 0.35
    assert abs(att_duplamente_robusto(y, e, t, x) - 2.0) < 0.2

    # Dupla robustez: escore mal especificado (sem x1), desfecho correto -> DR acerta, IPW erra.
    e_ruim = estimar_escore(x[["x2"]], d["t"], "logit")
    assert abs(att_ipw(y, e_ruim, t) - 2.0) > 0.5
    assert abs(att_duplamente_robusto(y, e_ruim, t, x) - 2.0) < 0.2

    dd = d.rename(columns={"t": "tratado", "y": "delta_taxa"})
    assert abs(pipeline_att(dd, ["x1", "x2"], estimador="dr") - 2.0) < 0.2
    assert abs(pipeline_att(dd, ["x1", "x2"], estimador="pareamento", vizinhos=5) - 2.0) < 0.35
