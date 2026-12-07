import config
import psycopg
 
def main():
    with config.conectar() as conexao:
        config.carregar_instituicoes(conexao)
        config.carregar_cursos(conexao)
        config.carregar_instituicao_curso(conexao)
 
 
if __name__ == "__main__":
    main()
 