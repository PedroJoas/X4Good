"""Conexão com o Neo4j local.

Teste com: python -m app.banco
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

_driver = None


def obter_driver():
    """Cria o driver uma única vez e o reutiliza."""
    global _driver
    if _driver is None:
        if not PASSWORD:
            raise RuntimeError("Defina NEO4J_PASSWORD no arquivo .env")
        _driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    return _driver


def executar(consulta, **parametros):
    """Executa um comando Cypher e devolve uma lista de dicionários."""
    resultado = obter_driver().execute_query(
        consulta, parameters_=parametros, database_=DATABASE
    )
    return [registro.data() for registro in resultado.records]


def fechar_conexao():
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


if __name__ == "__main__":
    try:
        obter_driver().verify_connectivity()
        executar("RETURN 1 AS ok")
        print("Conexão com o Neo4j OK")
    except Exception as erro:
        print(f"Falha na conexão: {erro}")
        raise SystemExit(1)
    finally:
        fechar_conexao()
