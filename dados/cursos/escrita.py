import pandas as pd
import psycopg
from helpers.database.gravar_banco import gravar_no_banco

TABELA = "tb_curso"
COLUNAS = [
    "co_curso_educ_profissional",
    "no_curso_educ_profissional",
    "id_area_curso_profissional",
    "no_area_curso_profissional",
]

def gravar_cursos(conexao: psycopg.Connection, cursos: pd.DataFrame):
    return gravar_no_banco(conexao, cursos, TABELA, COLUNAS)