import os
from pathlib import Path

import pandas as pd

ARQUIVO_CSV = "Tabela_Matricula_2025_V2.csv"
ARQUIVO_ESCOLA_CSV = "Tabela_Escola_2025_V2.csv"

REGIOES = ["Nordeste", "Sudeste"]

COLUNAS_OBRIGATORIAS_ESCOLA = [
    "CO_ENTIDADE",
    "NO_REGIAO",
    "IN_INTERNET",
    "IN_BIBLIOTECA",
    "IN_LABORATORIO_INFORMATICA",
    "IN_QUADRA_ESPORTES",
    "IN_AGUA_POTAVEL",
    "IN_ESGOTO_INEXISTENTE",
]

COLUNAS_INDICADORES = [
    "IN_INTERNET",
    "IN_BIBLIOTECA",
    "IN_LAB_INFORMATICA",
    "IN_QUADRA",
    "IN_ACESSIBILIDADE",
    "IN_AGUA_POTAVEL",
    "IN_ESGOTO",
]


def _possui_indicador(lote, colunas):
    valores = lote[colunas].fillna("").apply(
        lambda coluna: coluna.astype(str).str.strip().eq("1")
    )
    return valores.any(axis=1)


def ler_indicadores_escola(caminho_csv=None):
    caminho_csv = Path(
        caminho_csv or os.getenv("CENSO_ESCOLA_CSV") or ARQUIVO_ESCOLA_CSV
    )
    if not caminho_csv.is_file():
        raise FileNotFoundError(f"CSV de escolas não encontrado: {caminho_csv}")

    colunas_csv = pd.read_csv(
        caminho_csv,
        sep=";",
        encoding="latin1",
        dtype=str,
        nrows=0,
    ).columns.str.strip().str.upper().tolist()

    ausentes = [
        coluna for coluna in COLUNAS_OBRIGATORIAS_ESCOLA
        if coluna not in colunas_csv
    ]
    if ausentes:
        raise ValueError(
            "O CSV de escolas não contém as colunas necessárias: "
            + ", ".join(ausentes)
        )

    colunas_acessibilidade = [
        coluna for coluna in colunas_csv
        if coluna.startswith("IN_ACESSIBILIDADE_")
        and not coluna.endswith("_INEXISTENTE")
    ]
    colunas_esgoto = [
        coluna for coluna in colunas_csv
        if coluna.startswith("IN_ESGOTO_")
        and coluna != "IN_ESGOTO_INEXISTENTE"
    ]
    if not colunas_acessibilidade or not colunas_esgoto:
        raise ValueError(
            "O CSV de escolas precisa ter colunas de acessibilidade e esgoto."
        )

    colunas_necessarias = set(COLUNAS_OBRIGATORIAS_ESCOLA)
    colunas_necessarias.update(colunas_acessibilidade + colunas_esgoto)

    lotes_indicadores = []
    with pd.read_csv(
        caminho_csv,
        sep=";",
        encoding="latin1",
        dtype=str,
        usecols=lambda coluna: coluna.strip().upper() in colunas_necessarias,
        chunksize=50_000,
    ) as leitor:
        for lote in leitor:
            lote.columns = lote.columns.str.strip().str.upper()
            lote = lote[lote["NO_REGIAO"].isin(REGIOES)].copy()
            if lote.empty:
                continue

            indicadores = pd.DataFrame({
                "CO_ENTIDADE": lote["CO_ENTIDADE"].str.strip(),
                "IN_INTERNET": _possui_indicador(lote, ["IN_INTERNET"]),
                "IN_BIBLIOTECA": _possui_indicador(lote, ["IN_BIBLIOTECA"]),
                "IN_LAB_INFORMATICA": _possui_indicador(
                    lote, ["IN_LABORATORIO_INFORMATICA"]
                ),
                "IN_QUADRA": _possui_indicador(lote, ["IN_QUADRA_ESPORTES"]),
                "IN_ACESSIBILIDADE": _possui_indicador(
                    lote, colunas_acessibilidade
                ),
                "IN_AGUA_POTAVEL": _possui_indicador(
                    lote, ["IN_AGUA_POTAVEL"]
                ),
                "IN_ESGOTO": _possui_indicador(lote, colunas_esgoto),
            })
            lotes_indicadores.append(indicadores)

    if not lotes_indicadores:
        return pd.DataFrame(columns=["CO_ENTIDADE", *COLUNAS_INDICADORES])

    indicadores = pd.concat(lotes_indicadores, ignore_index=True)
    if (
        indicadores["CO_ENTIDADE"].isna().any()
        or indicadores["CO_ENTIDADE"].eq("").any()
    ):
        raise ValueError("O CSV de escolas contém instituição sem CO_ENTIDADE.")
    if indicadores["CO_ENTIDADE"].duplicated().any():
        raise ValueError("O CSV de escolas contém CO_ENTIDADE duplicado.")

    return indicadores


def ler_csv(caminho_matricula=None, caminho_escola=None):
    indicadores = ler_indicadores_escola(caminho_escola)

    with pd.read_csv(
        caminho_matricula or ARQUIVO_CSV,
        sep=";",
        encoding="latin1",
        dtype=str,
        chunksize=50_000,
    ) as leitor:
        for lote in leitor:
            lote.columns = lote.columns.str.strip().str.upper()

            # Filtra diretamente pela região presente no CSV
            lote = lote[lote["NO_REGIAO"].isin(REGIOES)].copy()

            if lote.empty:
                continue

            lote["CO_ENTIDADE"] = lote["CO_ENTIDADE"].str.strip()
            lote = lote.merge(
                indicadores,
                on="CO_ENTIDADE",
                how="left",
                validate="many_to_one",
                indicator=True,
            )
            sem_indicador = lote["_merge"] != "both"
            if sem_indicador.any():
                entidades = (
                    lote.loc[sem_indicador, "CO_ENTIDADE"]
                    .drop_duplicates()
                    .head(5)
                )
                raise ValueError(
                    "Não foram encontrados indicadores no CSV de escolas para "
                    f"CO_ENTIDADE: {', '.join(entidades)}"
                )

            yield lote.drop(columns="_merge")