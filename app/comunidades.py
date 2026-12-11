"""Comunidades criadas pelo Louvain (requer o plugin GDS): python -m app.comunidades"""
from app.banco import executar, fechar_conexao

GRAFO = "redesocial"


class Comunidade:
    def detectar(self):
        executar("MATCH (c:Community {source: 'louvain'}) DETACH DELETE c")

        tipos = executar("""
        MATCH (:User)-[r:FOLLOWS|FRIEND_OF]->(:User)
        RETURN DISTINCT type(r) AS tipo
        """)
        if not tipos:
            return []
        relacoes = {t["tipo"]: {"orientation": "UNDIRECTED"} for t in tipos}

        remover = "CALL gds.graph.drop($grafo, false) YIELD graphName RETURN graphName"
        executar(remover, grafo=GRAFO)
        executar("""
        CALL gds.graph.project($grafo, 'User', $relacoes) YIELD graphName
        RETURN graphName
        """, grafo=GRAFO, relacoes=relacoes)

        try:
            return executar("""
            CALL gds.louvain.stream($grafo) YIELD nodeId, communityId
            WITH communityId, collect(gds.util.asNode(nodeId)) AS membros
            WHERE size(membros) > 1
            MERGE (c:Community {id: 'louvain-' + toString(communityId)})
            SET c.name = 'Grupo ' + toString(communityId), c.source = 'louvain'
            FOREACH (u IN membros | MERGE (u)-[:MEMBER_OF]->(c))
            RETURN c.name AS grupo, [u IN membros | u.username] AS membros
            """, grafo=GRAFO)
        finally:
            executar(remover, grafo=GRAFO)

    def recomendar(self, usuario_id, limite=5):
        consulta = """
        MATCH (u:User {id: $usuario_id})-[:FOLLOWS]-(m:User)-[:MEMBER_OF]->(c:Community)
        WHERE NOT (u)-[:MEMBER_OF]->(c) AND NOT (u)-[:BLOCKED]-(m)
        RETURN c.name AS grupo, count(DISTINCT m) AS conhecidos
        ORDER BY conhecidos DESC, grupo LIMIT $limite
        """
        return executar(consulta, usuario_id=usuario_id, limite=limite)


if __name__ == "__main__":
    try:
        for grupo in Comunidade().detectar():
            print(grupo["grupo"], grupo["membros"])
    finally:
        fechar_conexao()
