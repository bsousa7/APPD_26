"""Funções de estimação reutilizadas no caderno 02.

Ficam aqui apenas operações genéricas e repetidas (balanceamento, bootstrap,
tabela-síntese e MDE). As especificações dos modelos ficam no caderno, onde
cada escolha é justificada em markdown.
"""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd
from scipy import stats

from appd import SEMENTE


def smd(x_trat: pd.Series, x_ctrl: pd.Series, w_trat=None, w_ctrl=None) -> float:
    """Diferença média padronizada (desvio-padrão combinado sem pesos)."""
    m1 = np.average(x_trat, weights=w_trat)
    m0 = np.average(x_ctrl, weights=w_ctrl)
    dp = np.sqrt((np.var(x_trat, ddof=1) + np.var(x_ctrl, ddof=1)) / 2)
    return float((m1 - m0) / dp) if dp > 0 else 0.0


def tabela_balanceamento(
    dados: pd.DataFrame,
    covariaveis: list[str],
    col_trat: str,
    pesos: pd.Series | None = None,
) -> pd.DataFrame:
    """Médias por grupo e SMD de cada covariável (com ou sem pesos)."""
    t = dados[col_trat] == 1
    w = pesos if pesos is not None else pd.Series(1.0, index=dados.index)
    linhas = []
    for c in covariaveis:
        linhas.append(
            {
                "covariavel": c,
                "media_tratados": np.average(dados.loc[t, c], weights=w[t]),
                "media_controles": np.average(dados.loc[~t, c], weights=w[~t]),
                "smd": smd(dados.loc[t, c], dados.loc[~t, c], w[t], w[~t]),
            }
        )
    return pd.DataFrame(linhas)


def bootstrap(
    dados: pd.DataFrame,
    estimador: Callable[[pd.DataFrame], float],
    n_reps: int = 1000,
    semente: int = SEMENTE,
    alpha: float = 0.05,
) -> dict:
    """Bootstrap não paramétrico (reamostragem de linhas) com IC por percentil."""
    rng = np.random.default_rng(semente)
    n = len(dados)
    estimativas = np.array(
        [estimador(dados.iloc[rng.integers(0, n, n)]) for _ in range(n_reps)]
    )
    ponto = estimador(dados)
    return {
        "estimativa": ponto,
        "ep": float(np.std(estimativas, ddof=1)),
        "ic_inf": float(np.quantile(estimativas, alpha / 2)),
        "ic_sup": float(np.quantile(estimativas, 1 - alpha / 2)),
        "n_reps": n_reps,
        # posição da estimativa pontual na distribuição do bootstrap (≈ 0,5 se simétrica)
        "percentil_ponto": float((estimativas <= ponto).mean()),
    }


SINTESE: list[dict] = []


def registrar(metodo: str, estimativa: float, ep: float, ic_inf: float,
              ic_sup: float, n: int, nota: str = "") -> None:
    """Acrescenta uma linha à tabela-síntese (tab08_sintese)."""
    SINTESE.append(
        {"metodo": metodo, "estimativa": estimativa, "ep": ep,
         "ic95_inf": ic_inf, "ic95_sup": ic_sup, "n": n, "nota": nota}
    )


def tabela_sintese() -> pd.DataFrame:
    return pd.DataFrame(SINTESE)


def mde(ep: float, alpha: float = 0.05, poder: float = 0.80) -> float:
    """Efeito mínimo detectável (bicaudal): (z_{1-α/2} + z_{poder}) × EP."""
    return float((stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(poder)) * ep)


def _numero_br(v: float, decimais: int) -> str:
    """1234.5 -> '1.234,50'; -0.36 -> '−0,36' (padrão brasileiro, sinal de menos tipográfico)."""
    if round(v, decimais) == 0:
        v = 0.0  # evita "−0,00"
    texto = f"{v:,.{decimais}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "\u2212" + texto[1:] if texto.startswith("-") else texto


def exportar_tabela(df: pd.DataFrame, pasta, nome: str, decimais: int = 2,
                    rotulos: dict[str, str] | None = None, colunas: list[str] | None = None) -> None:
    """Grava `nome`.csv (todas as colunas, nomes originais) e `nome`.tex (corpo
    da tabela para \\input no artigo).

    No .tex: só `colunas` (se dadas), cabeçalhos trocados por `rotulos`, números
    no padrão brasileiro (vírgula decimal; inteiros com separador de milhar),
    texto à esquerda e números à direita, booktabs. Título, fonte e nota ficam
    no ambiente table do artigo (PLANO.md, seção 8.2).
    """
    from pathlib import Path

    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    df.to_csv(pasta / f"{nome}.csv", index=False)

    tex = df[colunas].copy() if colunas else df.copy()
    alinhamento = ""
    for col in tex.columns:
        serie = tex[col]
        if pd.api.types.is_numeric_dtype(serie) and not pd.api.types.is_bool_dtype(serie):
            validos = serie.dropna()
            inteiro = len(validos) > 0 and np.allclose(validos, np.round(validos))
            tex[col] = [("" if pd.isna(v) else _numero_br(float(v), 0 if inteiro else decimais))
                        for v in serie]
            alinhamento += "r"
        else:
            tex[col] = serie.astype("string").fillna("")
            alinhamento += "l"
    if rotulos:
        tex = tex.rename(columns=rotulos)
    corpo = tex.to_latex(index=False, escape=True, column_format=alinhamento)
    (pasta / f"{nome}.tex").write_text(corpo, encoding="utf-8")


def exportar_numeros(valores: dict[str, tuple[float, int]], pasta, nome: str = "numeros") -> None:
    """Grava `nome.tex` com um \\defvalor{chave}{número} por valor citado no texto do artigo.

    `valores`: chave (só letras) -> (valor, casas decimais). Os números saem no padrão
    brasileiro, como nas tabelas; o artigo os lê com \\valor{chave}, sem redigitar.
    Grava também `nome.csv` (chave, valor bruto) para conferência.
    """
    from pathlib import Path

    pasta = Path(pasta)
    linhas, brutos = [], []
    for chave, (valor, decimais) in valores.items():
        if not chave.isalpha():
            raise ValueError(f"chave inválida para LaTeX: {chave!r}")
        if valor is None or not np.isfinite(valor):
            raise ValueError(f"valor ausente: {chave}")
        linhas.append(f"\\defvalor{{{chave}}}{{{_numero_br(float(valor), decimais)}}}")
        brutos.append({"chave": chave, "valor": float(valor), "decimais": decimais})
    cabecalho = "% Gerado pelo caderno 02_analise (estimacao.exportar_numeros). Não editar à mão."
    (pasta / f"{nome}.tex").write_text(cabecalho + "\n" + "\n".join(linhas) + "\n", encoding="utf-8")
    pd.DataFrame(brutos).to_csv(pasta / f"{nome}.csv", index=False)
