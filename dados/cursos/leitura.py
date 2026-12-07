import pandas as pd

ARQUIVO_CSV = "Tabela_Curso_Tecnico_2025_V2.csv"

REGIOES = ["Nordeste", "Sudeste"]

COLUNAS_CURSO = [
    "CO_CURSO_EDUC_PROFISSIONAL",
    "NO_CURSO_EDUC_PROFISSIONAL",
    "ID_AREA_CURSO_PROFISSIONAL",
    "NO_AREA_CURSO_PROFISSIONAL",
]


def ler_cursos():
    codigos_lidos = []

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

        cursos = lote[COLUNAS_CURSO].copy()

        cursos.columns = cursos.columns.str.lower()

        cursos = cursos.drop_duplicates(subset="co_curso_educ_profissional")

        ja_foi_lido = cursos["co_curso_educ_profissional"].isin(codigos_lidos)

        cursos = cursos[~ja_foi_lido]

        if cursos.empty:
            continue

        codigos_lidos.extend(cursos["co_curso_educ_profissional"])

        yield cursos