"""Testes do DiD com painéis simulados de efeito conhecido."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from appd.did import (  # noqa: E402
    callaway_santanna,
    decomposicao_bacon,
    estudo_eventos_twfe,
    twfe,
    twfe_por_demeaning,
)


def _painel(n=800, efeito=-2.0, dinamico=0.0, semente=3):
    """Adoção escalonada; efeito = efeito + dinamico × anos desde o tratamento."""
    rng = np.random.default_rng(semente)
    coortes = rng.choice([0, 2013, 2014, 2016, 2019], size=n, p=[0.4, 0.15, 0.2, 0.15, 0.1])
    linhas = []
    for i, g in enumerate(coortes):
        a = rng.normal(30, 8)
        for t in range(2008, 2025):
            tratado = g > 0 and t >= g
            tau = (efeito + dinamico * (t - g)) if tratado else 0.0
            linhas.append({"cod6": f"{i:06d}", "ano": t, "g": int(g), "D": int(tratado),
                           "y": a + 0.3 * (t - 2008) + tau + rng.normal(0, 2)})
    return pd.DataFrame(linhas)


def test_twfe_e_callaway_santanna_recuperam_efeito_constante():
    p = _painel()
    r = twfe(p, "y")
    assert abs(r["estimativa"] + 2.0) < 0.3 and r["ic_inf"] < -2.0 < r["ic_sup"]
    cs = callaway_santanna(p, "y")
    assert abs(cs["simples"]["estimativa"] + 2.0) < 0.3
    assert {"k", "estimativa", "ep", "ic_inf", "ic_sup"} <= set(cs["evento"].columns)
    assert len(cs["coorte"]) == 4


def test_estudo_eventos_sem_pretendencia():
    p = _painel()
    ee = estudo_eventos_twfe(p, "y", janela=(-4, 6))
    coef = ee["coeficientes"].set_index("k")
    assert coef.loc[-1, "estimativa"] == 0.0
    assert coef.loc[[-4, -3, -2], "estimativa"].abs().max() < 0.6
    assert abs(coef.loc[[0, 1, 2], "estimativa"].mean() + 2.0) < 0.5
    assert ee["teste_pre"]["p_valor"] > 0.01 and ee["teste_pre"]["gl"] == 3


def test_bacon_reproduz_o_twfe():
    p = _painel(dinamico=-0.5)  # efeitos dinâmicos: comparações 2×2 diferem entre si
    b = decomposicao_bacon(p, "y")
    assert np.isclose(b["peso"].sum(), 1.0)
    assert set(b["tipo"]) == {"Tratado × nunca tratado", "Precoce × tardio (tardio como controle)",
                              "Tardio × precoce (precoce como controle)"}
    beta_dd = twfe_por_demeaning(p, "y")
    assert np.isclose((b["peso"] * b["estimativa"]).sum(), beta_dd, atol=1e-8)
    assert np.isclose(twfe(p, "y")["estimativa"], beta_dd, atol=1e-6)


def test_callaway_santanna_com_covariaveis():
    p = _painel()
    rng = np.random.default_rng(1)
    x = pd.Series(rng.normal(size=p["cod6"].nunique()), index=p["cod6"].unique())
    p["x1"] = p["cod6"].map(x)
    cs = callaway_santanna(p, "y", covariaveis=["x1"])
    assert abs(cs["simples"]["estimativa"] + 2.0) < 0.3
