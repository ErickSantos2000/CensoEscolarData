import pandas as pd
import psycopg
from helpers.database.gravar_banco import gravar_no_banco

TABELA = "tb_instituicao_curso"
COLUNAS = [
    "id_instituicao",
    "id_curso",
    "qt_curso_tec",
    "qt_mat_curso_tec",
]


def gravar_instituicao_curso(conexao: psycopg.Connection, ofertas: pd.DataFrame):
    return gravar_no_banco(conexao, ofertas, TABELA, COLUNAS)