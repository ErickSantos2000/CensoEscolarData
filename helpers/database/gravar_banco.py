import io
import pandas as pd
import psycopg

# receve uma conexão ativa com PostgreSQL
# recebe um pedaço dos dados ja lidos.
def gravar_no_banco(conexao: psycopg.Connection, lote: pd.DataFrame, tabela: str, colunas: list):
    lote = lote[colunas]

    buffer = io.StringIO()
    lote.to_csv(buffer, index=False, header=False)

    comando = f"COPY {tabela} ({', '.join(colunas)}) FROM STDIN WITH (FORMAT csv)"

    with conexao.cursor() as cursor:
        with cursor.copy(comando) as copy:
            copy.write(buffer.getvalue())

    return len(lote)