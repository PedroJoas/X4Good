"""Menu da aplicação: python -m app.menu"""
from uuid import uuid4

from app.banco import fechar_conexao
from app.comunidades import Comunidade
from app.conteudo import Conteudo
from app.usuarios import Usuario

usuarios, conteudo, comunidades = Usuario(), Conteudo(), Comunidade()

MENU = """
=== X4Good ===
1. Cadastrar usuário
2. Ver perfil
3. Seguir / parar de seguir / bloquear
4. Postar
5. Curtir / comentar / compartilhar / marcar
6. Ver recomendações
7. Criar comunidades (Louvain)
8. Listar usuários e posts
9. Eventos e anúncios
0. Sair"""


def perguntar(rotulo):
    return input(f"{rotulo}: ").strip()


def novo_id(prefixo):
    return f"{prefixo}-{uuid4().hex[:6]}"


def mostrar(linhas):
    for linha in linhas:
        valores = (str(v).replace("\n", " ")[:80] for v in linha.values())
        print("  " + " | ".join(valores))
    if not linhas:
        print("  (nada encontrado)")


def avisar(deu_certo):
    print("Feito!" if deu_certo else "Não foi possível. Confira os ids ou se há bloqueio.")


def cadastrar():
    username = perguntar("Username")
    if not username:
        return print("O username é obrigatório.")
    localizacao = perguntar("Localização (opcional)") or None
    usuario_id = novo_id("u")
    if usuarios.criar(usuario_id, username, localizacao):
        print("Cadastrado com o id", usuario_id)
    else:
        print("Esse username já existe.")


def ver_perfil():
    perfil = usuarios.buscar(perguntar("Seu id"))
    mostrar([perfil] if perfil else [])


def relacionar():
    opcao = perguntar("1 seguir, 2 parar de seguir, 3 bloquear")
    if opcao not in ("1", "2", "3"):
        return print("Opção inválida.")
    eu, outro = perguntar("Seu id"), perguntar("Id do outro usuário")
    if opcao == "1":
        resultado = usuarios.seguir(eu, outro)
        avisar(resultado is not None)
        if resultado and resultado["mutuo"]:
            print("Vocês se seguem: agora são amigos.")
    elif opcao == "2":
        avisar(usuarios.parar_de_seguir(eu, outro))
    else:
        avisar(usuarios.bloquear(eu, outro))


def postar():
    usuario_id, texto, topico = perguntar("Seu id"), perguntar("Texto"), perguntar("Tópico")
    if not texto or not topico:
        return print("Texto e tópico são obrigatórios.")
    tags = perguntar("Hashtags separadas por espaço (opcional)").replace("#", "").split()
    post_id = novo_id("p")
    if conteudo.criar_post(usuario_id, post_id, texto, topico, hashtags=tags):
        print("Publicado com o id", post_id)
    else:
        avisar(False)


def interagir():
    opcao = perguntar("1 curtir, 2 comentar, 3 compartilhar, 4 marcar alguém")
    if opcao not in ("1", "2", "3", "4"):
        return print("Opção inválida.")
    usuario_id = perguntar("Seu id")
    mostrar(conteudo.listar_posts(usuario_id))
    post_id = perguntar("Id do post")
    if opcao == "1":
        avisar(conteudo.curtir(usuario_id, post_id))
    elif opcao == "2":
        texto = perguntar("Comentário")
        avisar(conteudo.comentar(usuario_id, post_id, novo_id("cm"), texto))
    elif opcao == "3":
        avisar(conteudo.compartilhar(usuario_id, post_id))
    else:
        avisar(conteudo.marcar_usuario(perguntar("Id de quem marcar"), post_id))


def ver_recomendacoes():
    usuario_id = perguntar("Seu id")
    for titulo, metodo in (("Pessoas", usuarios.recomendar),
                           ("Comunidades", comunidades.recomendar)):
        print(titulo)
        mostrar(metodo(usuario_id))

def criar_comunidades():
    mostrar(comunidades.detectar())


def listar():
    print("Usuários")
    mostrar(usuarios.listar())
    usuario_id = perguntar("Ver posts como qual usuário (id)")
    mostrar(conteudo.listar_posts(usuario_id))

def eventos_e_anuncios():
    opcao = perguntar("1 criar evento, 2 participar de evento, 3 criar anúncio, 4 ver anúncio")
    if opcao in ("1", "3"):
        nome = perguntar("Nome do evento" if opcao == "1" else "Título do anúncio")
        if not nome:
            return print("O nome é obrigatório.")
        if opcao == "1":
            item_id, criar = novo_id("e"), usuarios.criar_evento
        else:
            item_id, criar = novo_id("a"), usuarios.criar_anuncio
        criar(item_id, nome)
        print("Criado com o id", item_id)
    elif opcao == "2":
        usuario_id = perguntar("Seu id")
        mostrar(usuarios.listar_eventos())
        avisar(usuarios.participar_evento(usuario_id, perguntar("Id do evento")))
    elif opcao == "4":
        usuario_id = perguntar("Seu id")
        mostrar(usuarios.listar_anuncios())
        avisar(usuarios.ver_anuncio(usuario_id, perguntar("Id do anúncio")))
    else:
        print("Opção inválida.")


OPCOES = {"1": cadastrar, "2": ver_perfil, "3": relacionar, "4": postar,
          "5": interagir, "6": ver_recomendacoes, "7": criar_comunidades, "8": listar, "9": eventos_e_anuncios}


def principal():
    try:
        while True:
            print(MENU)
            escolha = perguntar("Opção")
            if escolha == "0":
                break
            acao = OPCOES.get(escolha)
            if not acao:
                print("Opção inválida.")
                continue
            try:
                acao()
            except Exception as erro:  # mantém o menu aberto se o banco falhar
                print("Erro:", erro)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        fechar_conexao()


if __name__ == "__main__":
    principal()