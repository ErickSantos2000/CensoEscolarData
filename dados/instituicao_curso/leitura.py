import pandas as pd
import psycopg

ARQUIVO_CSV = "Tabela_Curso_Tecnico_2025_V2.csv"

REGIOES = ["Nordeste", "Sudeste"]

COLUNAS_OFERTA = [
    "CO_ENTIDADE",
    "CO_CURSO_EDUC_PROFISSIONAL",
    "QT_CURSO_TEC",
    "QT_MAT_CURSO_TEC",
]


def buscar_ids(conexao: psycopg.Connection, tabela: str, coluna_codigo: str, coluna_id: str) -> pd.DataFrame:
    with conexao.cursor() as cursor:
        cursor.execute(f"SELECT id AS {coluna_id}, {coluna_codigo} FROM {tabela}")
        linhas = cursor.fetchall()

    if linhas and isinstance(linhas[0], dict):
        return pd.DataFrame(linhas)

    return pd.DataFrame(linhas, columns=[coluna_id, coluna_codigo])


def ler_ofertas(ids_instituicao: pd.DataFrame, ids_curso: pd.DataFrame):
    ids_curso = ids_curso.copy()
    ids_curso["co_curso_educ_profissional"] = ids_curso["co_curso_educ_profissional"].astype(str)

    chaves_lidas = []

    for lote in pd.read_csv(
        ARQUIVO_CSV,
        sep=";",
        encoding="latin1",
        dtype=str,
        chunksize=50_000
    ):
        lote = lote[lote["NO_REGIAO"].isin(REGIOES)]

        if lote.empty:
            continue

        ofertas = lote[COLUNAS_OFERTA].copy()
        ofertas.columns = ofertas.columns.str.lower()

        ofertas["chave"] = ofertas["co_entidade"] + "_" + ofertas["co_curso_educ_profissional"]

        ofertas = ofertas.drop_duplicates(subset="chave")

        ja_foi_lido = ofertas["chave"].isin(chaves_lidas)
        ofertas = ofertas[~ja_foi_lido]

        if ofertas.empty:
            continue

        chaves_lidas.extend(ofertas["chave"])

        ofertas = (
            ofertas
            .merge(ids_instituicao, on="co_entidade")
            .merge(ids_curso, on="co_curso_educ_profissional")
        )

        if ofertas.empty:
            continue

        ofertas["qt_curso_tec"] = ofertas["qt_curso_tec"].fillna("0")
        ofertas["qt_mat_curso_tec"] = ofertas["qt_mat_curso_tec"].fillna("0")

        yield ofertas