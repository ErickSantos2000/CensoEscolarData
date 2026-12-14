import io
 
import pandas as pd
import psycopg

# tabela destino guardado numa constante
TABELA = "tb_instituicao_ensino"
 
# "conexao" abre conexão com o banco
# "lote" dataframe que ira gravar os dados
def gravar_no_banco(conexao: psycopg.Connection, lote: pd.DataFrame):
    colunas = [
        # são as colunas que serão preenchidas, na ordem em que serão enviadas
        "no_entidade",
        "co_entidade",
        "no_uf",
        "sg_uf",
        "co_uf",
        "no_municipio",
        "co_municipio",
        "nu_ano_censo",
        "qt_mat_bas",
        "qt_mat_inf",
        "qt_mat_fund",
        "qt_mat_med",
        "qt_mat_prof",
        "qt_mat_eja",
        "qt_mat_esp",
        "in_internet",
        "in_biblioteca",
        "in_lab_informatica",
        "in_quadra",
        "in_acessibilidade",
        "in_agua_potavel",
        "in_esgoto",
    ]

    # limita o dataframe as colunas especificadas
    lote = lote[colunas]

    # cria um "arquivo" que vive só na memória, sem gravar nada em disco
    buffer = io.StringIO()
    lote.to_csv(buffer, index=False, header=False) # escreve o DataFrame nesse arquivo em formato CSV
    
    comando = f"COPY {TABELA} ({', '.join(colunas)}) FROM STDIN WITH (FORMAT csv)"
 
    with conexao.cursor() as cursor:
        with cursor.copy(comando) as copy:
            copy.write(buffer.getvalue())
 
    return len(lote)
 