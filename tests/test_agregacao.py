"""Testes das regras de classificação e agregação (entradas fictícias mínimas,
usadas só para verificar a lógica das funções; nenhum dado real)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from appd.agregacao import (  # noqa: E402
    agregar_sih,
    classificar_cid,
    cod_ibge7_para_cod6,
    contar_equipes,
    contar_incentivos,
    contar_polos,
    interpolar_populacao,
    montar_painel,
    primeiro_ano_tratamento,
    somar_leitos,
)
from appd.armazenamento import com_checkpoint  # noqa: E402
from appd.download import _ler_parquets  # noqa: E402
from appd.estimacao import mde  # noqa: E402


def test_classificar_cid_limites():
    cid = pd.Series(["I10", "I159", "I16", "I60", "I699", "E10", "E149",
                     "E15", "K35", "K38.0", "K39", "J18", None, "i110"])
    esperado = ["hipertensao", "hipertensao", pd.NA, "avc", "avc", "diabetes",
                "diabetes", pd.NA, "apendicite", "apendicite", pd.NA, pd.NA,
                pd.NA, "hipertensao"]
    obtido = classificar_cid(cid).tolist()
    for o, e in zip(obtido, esperado):
        assert (pd.isna(o) and pd.isna(e)) or o == e


def test_cod6():
    assert cod_ibge7_para_cod6(pd.Series(["5300108"])).tolist() == ["530010"]


def test_agregar_sih_com_outras_e_ident():
    rd = pd.DataFrame({"MUNIC_RES": ["530010"] * 4 + ["120040"],
                       "ANO_CMPT": ["2024"] * 5,
                       "DIAG_PRINC": ["I10", "I109", "J180", "I10", "E11"],
                       "IDENT": ["1", "1", "1", "5", "1"]})
    ag = agregar_sih(rd).set_index(["cod6", "grupo", "ident"])["internacoes"]
    assert ag[("530010", "hipertensao", "1")] == 2
    assert ag[("530010", "hipertensao", "5")] == 1
    assert ag[("530010", "outras", "1")] == 1
    assert ag[("120040", "diabetes", "1")] == 1
    assert ag.sum() == len(rd)  # nenhuma AIH se perde na agregação


def test_polos_e_coorte():
    st = pd.DataFrame({"CNES": ["1", "2", "2", "3"],
                       "CODUFMUN": ["530010", "530010", "530010", "120040"],
                       "TP_UNID": ["74", "74", "74", "5"]})
    p = contar_polos(st, 2013)
    assert p.set_index("cod6")["n_polos"].to_dict() == {"530010": 2}
    painel = pd.DataFrame({"cod6": ["a", "a", "b"], "ano": [2012, 2013, 2014],
                           "n_polos": [0, 1, 1]})
    assert primeiro_ano_tratamento(painel).to_dict() == {"a": 2013, "b": 2014}


def test_incentivos_leitos_equipes():
    inc = pd.DataFrame({"CNES": ["1", "1", "2", "3"], "CODUFMUN": ["120040"] * 4,
                        "INCENTIV": ["81.12", "8113", "8113", "7000"]})
    assert contar_incentivos(inc, 2015, {"81.12", "81.13"}, "INCENTIV")["n_estab_incentivo"].tolist() == [2]
    vig = pd.DataFrame({"CNES": ["1", "2", "3"], "CODUFMUN": ["120040"] * 3,
                        "SGRUPHAB": ["8112"] * 3,
                        "CMPT_INI": ["201401", "201601", "201301"],
                        "CMPT_FIM": ["", "", "201506"]})
    # vigentes em 201512: só o CNES 1 (o 2 começa depois; o 3 terminou antes)
    assert contar_incentivos(vig, 2015, {"81.12"}, competencia=201512)["n_estab_incentivo"].tolist() == [1]
    lt = pd.DataFrame({"CODUFMUN": ["120040", "120040"], "QT_SUS": ["3", "4"],
                       "QT_EXIST": ["5", None]})
    assert somar_leitos(lt).iloc[0][["leitos_sus", "leitos_existentes"]].tolist() == [7, 5]
    ep = pd.DataFrame({"CODUFMUN": ["120040"] * 5, "TIPO_EQP": ["01", "01", "06", "06", "01"],
                       "DT_DESAT": [None, "20100501", "", "00000000", "20110301"]})
    eq = contar_equipes(ep, data_referencia="2010-12-31").set_index("tipo_eqp")["n_equipes"].to_dict()
    # desativada em 2010-05 sai; vazio, zeros (não é data) e desativada em 2011 contam como ativas
    assert eq == {"01": 2, "06": 2}


def test_codigos_incentivo_por_tipo():
    from appd.agregacao import codigos_incentivo_por_tipo

    inc = pd.DataFrame({"CNES": ["1", "2", "3", "1"], "SGRUPHAB": ["8112", "8112", "8104", "9999"],
                        "CMPT_INI": ["201401", "201401", "201401", "201701"], "CMPT_FIM": ["", "", "", ""]})
    st = pd.DataFrame({"CNES": ["1", "2", "3"], "TP_UNID": ["74", "02", "74"]})
    out = codigos_incentivo_por_tipo(inc, st, 201612).set_index("codigo")
    assert out.loc["8112", "n_estab"] == 2 and out.loc["8112", "n_estab_tipo74"] == 1
    assert out.loc["8104", "n_estab_tipo74"] == 1
    assert "9999" not in out.index  # não vigente em 201612


def test_interpolar_populacao():
    pop = pd.DataFrame({"cod6": ["a", "a", "b"], "ano": [2009, 2011, 2011],
                        "populacao": [100.0, 120.0, 50.0]})
    out = interpolar_populacao(pop, [2009, 2010, 2011]).set_index(["cod6", "ano"])
    assert out.loc[("a", 2010), "populacao"] == 110
    assert bool(out.loc[("a", 2010), "populacao_imputada"])
    assert not bool(out.loc[("a", 2011), "populacao_imputada"])
    assert np.isnan(out.loc[("b", 2009), "populacao"])  # não extrapola


def test_interpolar_populacao_tipos_do_sidra():
    """Como chega no Colab: valores numéricos anuláveis (Float64) e texto com '...'."""
    for valores in (pd.array([100.0, None, 120.0], dtype="Float64"),
                    pd.array(["100", "...", "120"], dtype="string")):
        pop = pd.DataFrame({"cod6": ["a"] * 3, "ano": [2009, 2010, 2011], "populacao": valores})
        pop = pop.loc[pop["ano"] != 2010] if valores.dtype == "Float64" else pop
        out = interpolar_populacao(pop, [2009, 2010, 2011]).set_index("ano")
        assert out.loc[2010, "populacao"] == 110 and bool(out.loc[2010, "populacao_imputada"])


def test_montar_painel():
    mun = pd.DataFrame({"cod6": ["a", "b"], "uf": ["AC", "AC"]})
    polos = pd.DataFrame({"cod6": ["a"], "ano": [2014], "n_polos": [1]})
    internacoes = pd.DataFrame({"cod6": ["a", "b"], "ano": [2013, 2014],
                                "grupo": ["avc", "avc"], "internacoes": [3, 2]})
    pop = pd.DataFrame({"cod6": ["a", "a", "b", "b"], "ano": [2013, 2014] * 2,
                        "populacao": [10.0, 11.0, 5.0, 6.0], "populacao_imputada": [False] * 4})
    p = montar_painel(mun, [2013, 2014], polos, internacoes, pop)
    assert len(p) == 4 and not p.duplicated(["cod6", "ano"]).any()
    assert p["n_polos"].tolist() == [0, 1, 0, 0]
    assert p["int_avc"].tolist() == [3, 0, 0, 2]
    assert {"int_hipertensao", "int_diabetes", "int_apendicite", "int_outras"} <= set(p.columns)


def test_checkpoint(tmp_path):
    chamadas = []

    def gerar():
        chamadas.append(1)
        return pd.DataFrame({"x": [1, 2]})

    arquivo = tmp_path / "parte.parquet"
    assert com_checkpoint(arquivo, gerar)["x"].sum() == 3
    assert com_checkpoint(arquivo, gerar)["x"].sum() == 3
    assert len(chamadas) == 1  # a segunda chamada leu do disco


def test_ler_parquets_coluna_ausente_nao_le_o_resto(tmp_path):
    caminho = tmp_path / "f.parquet"
    pd.DataFrame({"A": ["1"], "SENSIVEL": ["x"]}).to_parquet(caminho)
    df = _ler_parquets([str(caminho)], ["A", "INEXISTENTE"])
    assert list(df.columns) == ["A"]


def test_mde():
    assert abs(mde(1.0) - 2.8016) < 1e-3


def test_baixar_datasus_com_caminho_so_com_nome(tmp_path, monkeypatch):
    """Reproduz o caso do Colab: o PySUS devolve só o nome do arquivo."""
    import pysus

    from appd import download as dl

    cache = tmp_path / "cache"
    pasta = cache / "downloads" / "ftp" / "cnes" / "IN"
    pasta.mkdir(parents=True)
    monkeypatch.setattr(dl, "CACHE_DIR", cache)

    def cnes_falso(**kwargs):
        pd.DataFrame({"CNES": ["1"], "CODUFMUN": ["120040"], "CPF_CNPJ": ["sigiloso"],
                      "INCENTIV": ["8112"]}).to_parquet(pasta / "INAC1512.parquet")
        (pasta / "INAC1512.dbc").write_bytes(b"bruto")
        return ["INAC1512.parquet"]

    monkeypatch.setattr(pysus.ftp, "cnes", cnes_falso)
    df = dl.baixar_datasus("cnes", "AC", 2015, 12, grupo="IN", colunas=["CNES", "INCENTIV"])
    assert list(df.columns) == ["CNES", "INCENTIV"]  # CPF_CNPJ não é lido
    assert not (pasta / "INAC1512.parquet").exists()  # bruto apagado
    assert not (pasta / "INAC1512.dbc").exists()

    cnes_falso()
    esquema = dl.esquema_datasus("cnes", "AC", 2015, 12, grupo="IN")
    assert "INCENTIV" in set(esquema["coluna"])
    assert not (pasta / "INAC1512.parquet").exists()


def test_classificacao_idade_ignora_responsabilidade():
    from appd.download import _classificacao_idade

    meta = {"classificacoes": [
        {"id": 1, "nome": "Situação do domicílio"}, {"id": 2, "nome": "Sexo"},
        {"id": 287, "nome": "Idade"},
        {"id": 9, "nome": "Condição no domicílio e o compartilhamento da responsabilidade pelo domicílio"}]}
    assert _classificacao_idade(meta)["id"] == 287


def test_extrair_partes_paralelo_retentativa_e_retomada(tmp_path):
    import threading
    import time

    from appd.armazenamento import extrair_partes

    ativos, pico, chamadas, trava = [0], [0], {}, threading.Lock()

    def gerar(uf, ano):
        with trava:
            ativos[0] += 1
            pico[0] = max(pico[0], ativos[0])
            chamadas[(uf, ano)] = chamadas.get((uf, ano), 0) + 1
            n = chamadas[(uf, ano)]
        time.sleep(0.05)
        with trava:
            ativos[0] -= 1
        if uf == "RJ" and n == 1:
            raise RuntimeError("database is locked")  # falha passageira
        if uf == "SP":
            raise RuntimeError("FTP fora do ar")      # falha persistente
        return pd.DataFrame({"uf": [uf], "ano": [ano]})

    chaves = [(uf, 2015) for uf in ["AC", "AL", "AM", "AP", "BA", "RJ", "SP"]]
    arquivo = lambda uf, ano: tmp_path / f"{uf}_{ano}.parquet"
    falhas = []
    df = extrair_partes("teste", chaves, arquivo, gerar, falhas, simultaneos=3, espera_s=0.01)
    assert pico[0] == 3                                 # 3 partes ao mesmo tempo
    assert set(df["uf"]) == {"AC", "AL", "AM", "AP", "BA", "RJ"}  # RJ passou na 2ª tentativa
    assert [f["parte"] for f in falhas] == ["('SP', 2015)"] and chamadas[("SP", 2015)] == 3

    # Retomada: só a parte que falhou é chamada de novo.
    antes = dict(chamadas)
    extrair_partes("teste", chaves, arquivo, gerar, [], simultaneos=3, espera_s=0.01)
    assert {k for k in chamadas if chamadas[k] != antes[k]} == {("SP", 2015)}


def test_catalogo_pysus_baixado_uma_vez_com_threads(tmp_path, monkeypatch):
    import asyncio
    import threading
    import time

    from pysus.api.ducklake.catalog import adapters as ad

    from appd import download as dl

    downloads = []

    async def download_falso(self, local_path, remote_path, force=False, callback=None):
        downloads.append(force)
        time.sleep(0.1)
        local_path.write_bytes(b"catalogo")

    monkeypatch.setattr(ad.BaseAdapter, "_download_catalog", download_falso)
    monkeypatch.setattr(ad.BaseAdapter, "setup_engine", lambda self: "engine")
    monkeypatch.setattr(ad.BaseAdapter, "_appd_protegido", False, raising=False)
    dl.proteger_catalogo_pysus()

    destino = tmp_path / "catalog.duckdb"
    threads = [threading.Thread(target=lambda: asyncio.run(
        ad.BaseAdapter._download_catalog(None, destino, "public/catalog.duckdb"))) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert downloads == [False]  # três threads, um único download
    asyncio.run(ad.BaseAdapter._download_catalog(None, destino, "x"))
    assert downloads == [False]  # catálogo existente não é substituído
    asyncio.run(ad.BaseAdapter._download_catalog(None, destino, "x", force=True))
    assert downloads == [False, True]  # download forçado continua possível
    assert ad.BaseAdapter.setup_engine(None) == "engine"


def test_estado_pysus_com_threads(tmp_path, monkeypatch):
    """Vários clientes PySUS em threads usando o mesmo config.db (DuckDB real)."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    from pysus.api import client as cl

    from appd import download as dl

    for nome in ("get_local_file", "_update_state", "_delete_record", "__init__",
                 "get_local_hierarchy", "get_completed_remote_paths", "__aexit__"):
        monkeypatch.setattr(cl.PySUS, nome, getattr(cl.PySUS, nome))
    monkeypatch.setattr(cl.PySUS, "_appd_protegido", False, raising=False)
    dl.proteger_estado_pysus()

    banco = tmp_path / "config.db"

    async def uma_vez(i):
        p = cl.PySUS(db_path=banco)  # sem __aenter__: não abre o catálogo remoto
        arquivo = tmp_path / f"f{i}.parquet"
        arquivo.write_bytes(b"x")
        await p._update_state(arquivo, f"remoto/f{i}", "ftp", cl.DownloadStatus.COMPLETED)
        assert p.get_completed_remote_paths()
        await p._delete_record(str(tmp_path / "inexistente"))
        p.engine.dispose()

    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(lambda i: asyncio.run(uma_vez(i)), range(30)))
    assert len(cl.PySUS(db_path=banco).get_completed_remote_paths()) == 30


def test_arquivo_inexistente_nas_duas_origens(monkeypatch):
    import pysus
    import pytest

    from appd import download as dl

    monkeypatch.setattr(pysus.ftp, "cnes", lambda **kw: [])
    with pytest.raises(dl.ArquivoInexistente):
        dl.baixar_datasus("cnes", "RR", 2008, 12, grupo="IN")

    def falha_de_rede(**kw):
        raise ConnectionError("FTP fora do ar")

    monkeypatch.setattr(pysus.ftp, "cnes", falha_de_rede)
    with pytest.raises(RuntimeError) as erro:
        dl.baixar_datasus("cnes", "RR", 2008, 12, grupo="IN")
    assert not isinstance(erro.value, dl.ArquivoInexistente)


def test_unificar_distrito_federal():
    from appd.agregacao import somar_por_municipio, unificar_distrito_federal

    cod = pd.Series(["530010", "530040", "530180", "120040", "520010"])
    assert unificar_distrito_federal(cod).tolist() == ["530010", "530010", "530010", "120040", "520010"]
    df = pd.DataFrame({"cod6": ["530010", "530040", "120040"], "ano": [2015] * 3, "n": [1, 2, 3]})
    out = somar_por_municipio(df, ["cod6", "ano"], ["n"]).set_index("cod6")["n"].to_dict()
    assert out == {"530010": 3, "120040": 3}


def test_exportar_tabela_para_o_artigo(tmp_path):
    from appd.estimacao import exportar_tabela

    df = pd.DataFrame({"metodo": ["IPW", "% teste"], "estimativa": [-0.3586, 1234.5],
                       "n": [978.0, 5241.0], "interno": [1, 2]})
    exportar_tabela(df, tmp_path, "t", decimais=2, rotulos={"metodo": "Método", "n": "N"},
                    colunas=["metodo", "estimativa", "n"])
    tex = (tmp_path / "t.tex").read_text()
    assert "Método & estimativa & N" in tex and "interno" not in tex
    assert "\u22120,36" in tex and "1.234,50" in tex and "5.241" in tex and "5.241,00" not in tex
    assert "\\% teste" in tex and "{llr}" not in tex and "{lrr}" in tex
    from appd.estimacao import _numero_br
    assert [_numero_br(-0.001, 2), _numero_br(-0.4, 0), _numero_br(-2.5, 1)] == ["0,00", "0", "\u22122,5"]
    assert list(pd.read_csv(tmp_path / "t.csv").columns) == ["metodo", "estimativa", "n", "interno"]


def test_exportar_numeros_para_o_artigo(tmp_path):
    from appd.estimacao import exportar_numeros

    exportar_numeros({"attCS": (-0.1502, 2), "nMun": (5241, 0)}, tmp_path)
    tex = (tmp_path / "numeros.tex").read_text(encoding="utf-8")
    assert "\\defvalor{attCS}{−0,15}" in tex
    assert "\\defvalor{nMun}{5.241}" in tex
    assert (tmp_path / "numeros.csv").exists()
    import pytest
    with pytest.raises(ValueError):
        exportar_numeros({"att_cs": (1.0, 2)}, tmp_path)
    with pytest.raises(ValueError):
        exportar_numeros({"x": (float("nan"), 2)}, tmp_path)
