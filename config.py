import os

import psycopg
from dotenv import load_dotenv

from dados.instituicoes.leitura import ler_csv
from dados.instituicoes.escrita import gravar_no_banco
from dados.cursos.leitura import ler_cursos
from dados.cursos.escrita import gravar_cursos
from dados.instituicao_curso.leitura import ler_ofertas, buscar_ids
from dados.instituicao_curso.escrita import gravar_instituicao_curso

load_dotenv()


def conectar():
    # as variáveis de ambiente são lidas num lugar só
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


def carregar_instituicoes(conexao):
    total = 0

    for lote in ler_csv():
        lote.columns = lote.columns.str.lower()

        total += gravar_no_banco(conexao, lote)
        conexao.commit()

        print(f"Instituições inseridas: {total}")

    return total


def carregar_cursos(conexao):
    total = 0

    for lote in ler_cursos():
        total += gravar_cursos(conexao, lote)
        conexao.commit()

        print(f"Cursos inseridos: {total}")

    return total


def carregar_instituicao_curso(conexao):
    total = 0

    # busca os ids depois que instituições e cursos já foram gravados
    ids_instituicao = buscar_ids(conexao, "tb_instituicao_ensino", "co_entidade", "id_instituicao")
    ids_curso = buscar_ids(conexao, "tb_curso", "co_curso_educ_profissional", "id_curso")
    ids_curso["co_curso_educ_profissional"] = ids_curso["co_curso_educ_profissional"].astype(str)

    for lote in ler_ofertas(ids_instituicao, ids_curso):
        total += gravar_instituicao_curso(conexao, lote)
        conexao.commit()

        print(f"Ofertas inseridas: {total}")

    return total


def main():
    with conectar() as conexao:
        carregar_instituicoes(conexao)
        carregar_cursos(conexao)
        carregar_instituicao_curso(conexao)


if __name__ == "__main__":
    main()