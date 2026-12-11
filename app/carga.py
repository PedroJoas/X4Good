"""Alimenta o banco a partir do CSV: python -m app.carga"""
import ast
import random
from pathlib import Path

import pandas as pd
from neo4j.exceptions import ClientError

from app.banco import executar, fechar_conexao
from app.comunidades import Comunidade
from app.conteudo import Conteudo
from app.usuarios import Usuario

RAIZ = Path(__file__).resolve().parent.parent
COLUNAS = ["user_name", "user_location", "user_created", "date", "text", "hashtags", "is_retweet"]

usuarios, conteudo, comunidades = Usuario(), Conteudo(), Comunidade()


def criar_restricoes():
    texto = (RAIZ / "cypher" / "constraints.cypher").read_text(encoding="utf-8")
    for comando in texto.split(";"):
        if comando.strip():
            executar(comando)


def carregar_tweets():
    tweets = pd.read_csv(RAIZ / "covid19_tweets.csv", usecols=COLUNAS)
    contagem = tweets.user_name.value_counts()
    perfis = contagem[contagem == 10].index[:10]
    return tweets[tweets.user_name.isin(perfis) & (tweets.is_retweet == False)]


def ler_hashtags(valor):
    return [] if pd.isna(valor) else ast.literal_eval(valor)


def criar_usuarios(tweets):
    ids = {}
    unicos = tweets.drop_duplicates("user_name")
    for numero, linha in enumerate(unicos.itertuples(), start=1):
        ids[linha.user_name] = f"u{numero}"
        localizacao = None if pd.isna(linha.user_location) else linha.user_location
        usuarios.criar(ids[linha.user_name], linha.user_name, localizacao, linha.user_created)
    return ids


def criar_relacoes(ids):
    for a in ids:
        for b in ids:
            if a == b:
                continue
            sorteio = random.random()
            if sorteio < 0.05:
                usuarios.bloquear(a, b)
            elif sorteio < 0.40:
                usuarios.seguir(a, b)

def criar_conteudo(tweets, ids):
    posts = []
    linhas = tweets.sample(frac=1, random_state=random.randrange(10_000))
    for numero, linha in enumerate(linhas.itertuples(), start=1):
        autor = ids[linha.user_name]
        tags = ler_hashtags(linha.hashtags)

        # 40% dos textos tentam virar comentário em um post de outra pessoa.
        if random.random() < 0.4:
            outros = [post_id for post_id, dono in posts if dono != autor]
            random.shuffle(outros)
            if any(conteudo.comentar(autor, p, f"cm{numero}", linha.text, tags) for p in outros):
                continue

        post_id = f"p{numero}"
        if conteudo.criar_post(autor, post_id, linha.text, "covid19", linha.date, tags):
            posts.append((post_id, autor))
    return posts

def criar_curtidas(ids, posts):
    for usuario_id in ids:
        for post_id, dono in posts:
            if usuario_id != dono and random.random() < 0.15:
                conteudo.curtir(usuario_id, post_id)

 
def criar_eventos_e_anuncios(ids):
    eventos = ["rock in rio", "corrida de jangada", "Natal"]
    anuncios = ["roupas shein", "curso em video", "ifood"]
 
    for numero, nome in enumerate(eventos, start=1):
        usuarios.criar_evento(f"e{numero}", nome)
    for numero, titulo in enumerate(anuncios, start=1):
        usuarios.criar_anuncio(f"a{numero}", titulo)
 
    for usuario_id in ids:
        for numero in random.sample(range(1, len(eventos) + 1), random.randint(1, 2)):
            usuarios.participar_evento(usuario_id, f"e{numero}")
        for numero in random.sample(range(1, len(anuncios) + 1), random.randint(1, 2)):
            usuarios.ver_anuncio(usuario_id, f"a{numero}")

def principal():
    random.seed(42)
    try:
        criar_restricoes()
        tweets = carregar_tweets()
        ids = criar_usuarios(tweets)
        criar_relacoes(list(ids.values()))
        posts = criar_conteudo(tweets, ids)
        criar_curtidas(list(ids.values()), posts)
        criar_eventos_e_anuncios(list(ids.values()))
        print("Banco preparado")
        try:
            print(f"Comunidades criadas: {len(comunidades.detectar())}")
        except ClientError as erro:
            print("Comunidades não criadas. Confira o plugin GDS.", erro)
    finally:
        fechar_conexao()


if __name__ == "__main__":
    principal()
