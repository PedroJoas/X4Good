from datetime import datetime

from neo4j.exceptions import ConstraintError

from app.banco import executar

POST_COMUM = """
MATCH (u:User {id: $usuario_id}), (autor:User)-[:POSTED]->(p:Post {id: $post_id})
WHERE NOT (u)-[:BLOCKED]-(autor)
"""

class Conteudo:
    def criar_post(self, usuario_id, post_id, texto, topico, data=None, hashtags=()):
        consulta = """
        MATCH (u:User {id: $usuario_id})
        CREATE (u)-[:POSTED {timestamp: $data}]->(p:Post {id: $post_id, text: $texto})
        MERGE (t:Topic {id: $topico})
        MERGE (p)-[:HAS_TOPIC]->(t)
        FOREACH (tag IN $hashtags |
          MERGE (h:Hashtag {id: tag})
          MERGE (p)-[:HAS_HASHTAG]->(h))
        RETURN p.id AS id
        """
        try:
            return bool(executar(consulta, usuario_id=usuario_id, post_id=post_id,
                                 texto=texto, topico=topico,
                                 data=data or datetime.now(), hashtags=list(hashtags)))
        except ConstraintError:
            return False

    def _interagir(self, acao, usuario_id, post_id):
        return bool(executar(POST_COMUM + acao + " RETURN p.id AS id",
                             usuario_id=usuario_id, post_id=post_id))

    def curtir(self, usuario_id, post_id):
        return self._interagir("MERGE (u)-[r:LIKES]->(p) SET r.timestamp = datetime()",
                               usuario_id, post_id)

    def compartilhar(self, usuario_id, post_id):
        return self._interagir("MERGE (u)-[r:SHARES]->(p) SET r.timestamp = datetime()",
                               usuario_id, post_id)

    def marcar_usuario(self, usuario_id, post_id):
        return self._interagir("MERGE (u)-[r:TAGGED_IN]->(p) SET r.timestamp = datetime()",
                               usuario_id, post_id)

    def comentar(self, usuario_id, post_id, comentario_id, texto, hashtags=()):
        consulta = POST_COMUM + """
        CREATE (u)-[:POSTED {timestamp: datetime()}]->(c:Comment {id: $comentario_id, text: $texto})
        CREATE (c)-[:COMMENTS_ON {timestamp: datetime()}]->(p)
        FOREACH (tag IN $hashtags |
          MERGE (h:Hashtag {id: tag})
          MERGE (c)-[:HAS_HASHTAG]->(h))
        RETURN c.id AS id
        """
        try:
            return bool(executar(consulta, usuario_id=usuario_id, post_id=post_id,
                                 comentario_id=comentario_id, texto=texto,
                                 hashtags=list(hashtags)))
        except ConstraintError:
            return False

    def listar_posts(self, usuario_id):
        consulta = """
        MATCH (u:User {id: $usuario_id}), (a:User)-[:POSTED]->(p:Post)
        WHERE NOT (u)-[:BLOCKED]-(a)
        RETURN p.id AS id, a.username AS autor, p.text AS texto
        ORDER BY id
        """
        return executar(consulta, usuario_id=usuario_id)

    def recomendar_posts(self, usuario_id, limite=5):
        # Posts curtidos por quem você segue e que você ainda não curtiu.
        consulta = """
        MATCH (u:User {id: $usuario_id})-[:FOLLOWS]->(s:User)-[:LIKES]->(p:Post)<-[:POSTED]-(a:User)
        WHERE a <> u AND NOT (u)-[:LIKES]->(p) AND NOT (u)-[:BLOCKED]-(a)
        RETURN p.id AS id, a.username AS autor, p.text AS texto, count(DISTINCT s) AS curtidas
        ORDER BY curtidas DESC, id LIMIT $limite
        """
        return executar(consulta, usuario_id=usuario_id, limite=limite)
