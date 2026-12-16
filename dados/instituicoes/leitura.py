import os
 
import pandas as pd
 
ARQUIVO_CSV = "Tabela_Matricula_2025_V2.csv"
ARQUIVO_ESCOLA_CSV = "Tabela_Escola_2025_V2.csv"
REGIOES = ["Nordeste", "Sudeste"]
OPCOES_CSV = {"sep": ";", "encoding": "latin1", "dtype": str}
 
# indicador de saída -> coluna de origem
COLUNAS_DIRETAS = {
    "IN_INTERNET": "IN_INTERNET",
    "IN_BIBLIOTECA": "IN_BIBLIOTECA",
    "IN_LAB_INFORMATICA": "IN_LABORATORIO_INFORMATICA",
    "IN_QUADRA": "IN_QUADRA_ESPORTES",
    "IN_AGUA_POTAVEL": "IN_AGUA_POTAVEL",
}
 
 
def _filtrar(df):
    df.columns = df.columns.str.strip().str.upper()
    return df[df["NO_REGIAO"].isin(REGIOES)].copy()
 
 
def ler_indicadores_escola(caminho_csv=None):
    caminho = caminho_csv or os.getenv("CENSO_ESCOLA_CSV") or ARQUIVO_ESCOLA_CSV
    colunas = pd.read_csv(caminho, nrows=0, **OPCOES_CSV).columns.str.strip().str.upper()
 
    obrigatorias = ["CO_ENTIDADE", "NO_REGIAO", "IN_ESGOTO_INEXISTENTE",
                    *COLUNAS_DIRETAS.values()]
    ausentes = [c for c in obrigatorias if c not in colunas]
    if ausentes:
        raise ValueError(f"Colunas ausentes no CSV de escolas: {', '.join(ausentes)}")
 
    grupos = {destino: [origem] for destino, origem in COLUNAS_DIRETAS.items()}
    grupos["IN_ACESSIBILIDADE"] = [
        c for c in colunas
        if c.startswith("IN_ACESSIBILIDADE_") and not c.endswith("_INEXISTENTE")
    ]
    grupos["IN_AGUA_POTAVEL"] = grupos.pop("IN_AGUA_POTAVEL")  # mantém a ordem original
    grupos["IN_ESGOTO"] = [
        c for c in colunas
        if c.startswith("IN_ESGOTO_") and c != "IN_ESGOTO_INEXISTENTE"
    ]
    if not grupos["IN_ACESSIBILIDADE"] or not grupos["IN_ESGOTO"]:
        raise ValueError("O CSV de escolas precisa ter colunas de acessibilidade e esgoto.")
 
    usadas = set(obrigatorias).union(*grupos.values())
    escolas = _filtrar(pd.read_csv(
        caminho, usecols=lambda c: c.strip().upper() in usadas, **OPCOES_CSV
    ))
 
    codigos = escolas["CO_ENTIDADE"].str.strip()
    if codigos.fillna("").eq("").any():
        raise ValueError("O CSV de escolas contém instituição sem CO_ENTIDADE.")
    if codigos.duplicated().any():
        raise ValueError("O CSV de escolas contém CO_ENTIDADE duplicado.")
 
    # True se qualquer coluna do grupo for "1"
    return pd.DataFrame({"CO_ENTIDADE": codigos} | {
        destino: escolas[origens].apply(lambda c: c.str.strip()).eq("1").any(axis=1)
        for destino, origens in grupos.items()
    }).reset_index(drop=True)
 
 
def ler_csv(caminho_matricula=None, caminho_escola=None):
    indicadores = ler_indicadores_escola(caminho_escola)
 
    with pd.read_csv(
        caminho_matricula or ARQUIVO_CSV, chunksize=50_000, **OPCOES_CSV
    ) as leitor:
        for lote in map(_filtrar, leitor):
            if lote.empty:
                continue
 
            lote["CO_ENTIDADE"] = lote["CO_ENTIDADE"].str.strip()
            lote = lote.merge(indicadores, on="CO_ENTIDADE", how="left",
                              validate="many_to_one", indicator=True)
 
            faltando = lote.loc[lote["_merge"] != "both", "CO_ENTIDADE"].unique()[:5]
            if len(faltando):
                raise ValueError(
                    "Sem indicadores no CSV de escolas para CO_ENTIDADE: "
                    + ", ".join(map(str, faltando))
                )
 
            yield lote.drop(columns="_merge")
 