from datetime import datetime

from neo4j.exceptions import ConstraintError

from app.banco import executar

class Usuario:
    def criar(self, usuario_id, username, localizacao=None, data=None):
        consulta = """
        CREATE (:User {id: $usuario_id, username: $username,
                       location: $localizacao, createdAt: $data})
        """
        try:
            executar(consulta, usuario_id=usuario_id, username=username,
                     localizacao=localizacao, data=data or datetime.now())
            return True
        except ConstraintError:
            return False

    def buscar(self, usuario_id):
        consulta = """
        MATCH (u:User {id: $usuario_id})
        RETURN u.id AS id, u.username AS username,
               u.location AS localizacao, u.createdAt AS criado_em
        """
        resultado = executar(consulta, usuario_id=usuario_id)
        return resultado[0] if resultado else None

    def listar(self):
        return executar("MATCH (u:User) RETURN u.id AS id, u.username AS username ORDER BY id")

    def seguir(self, usuario_id, outro_id):
        consulta = """
        MATCH (a:User {id: $usuario_id}), (b:User {id: $outro_id})
        WHERE a <> b AND NOT (a)-[:BLOCKED]-(b)
        MERGE (a)-[r:FOLLOWS]->(b)
          ON CREATE SET r.timestamp = datetime()
        WITH a, b, EXISTS { (b)-[:FOLLOWS]->(a) } AS mutuo
        FOREACH (_ IN CASE WHEN mutuo THEN [1] ELSE [] END |
          MERGE (a)-[m:FRIEND_OF]-(b)
            ON CREATE SET m.timestamp = datetime())
        RETURN mutuo
        """
        resultado = executar(consulta, usuario_id=usuario_id, outro_id=outro_id)
        return resultado[0] if resultado else None

    def parar_de_seguir(self, usuario_id, outro_id):
        consulta = """
        MATCH (a:User {id: $usuario_id})-[r:FOLLOWS]->(b:User {id: $outro_id})
        OPTIONAL MATCH (a)-[m:FRIEND_OF]-(b)
        DELETE r, m
        RETURN count(*) AS total
        """
        return executar(consulta, usuario_id=usuario_id, outro_id=outro_id)[0]["total"] > 0

    def bloquear(self, usuario_id, outro_id):
        consulta = """
        MATCH (a:User {id: $usuario_id}), (b:User {id: $outro_id})
        WHERE a <> b
        MERGE (a)-[r:BLOCKED]->(b)
          ON CREATE SET r.timestamp = datetime()
        WITH a, b
        OPTIONAL MATCH (a)-[antiga:FOLLOWS|FRIEND_OF]-(b)
        DELETE antiga
        RETURN b.id AS id
        """
        return bool(executar(consulta, usuario_id=usuario_id, outro_id=outro_id))

    def recomendar(self, usuario_id, limite=5):
        consulta = """
        MATCH (u:User {id: $usuario_id})-[:FOLLOWS]-(m:User)-[:FOLLOWS]-(s:User)
        WHERE s <> u AND NOT (u)-[:FOLLOWS]->(s) AND NOT (u)-[:BLOCKED]-(s)
        RETURN s.id AS id, s.username AS username, count(DISTINCT m) AS em_comum
        ORDER BY em_comum DESC, id LIMIT $limite
        """
        return executar(consulta, usuario_id=usuario_id, limite=limite)
    
    def criar_evento(self, evento_id, nome):
        executar("MERGE (e:Event {id: $evento_id}) SET e.name = $nome",
                 evento_id=evento_id, nome=nome)
 
    def criar_anuncio(self, anuncio_id, titulo):
        executar("MERGE (a:Advertisement {id: $anuncio_id}) SET a.title = $titulo",
                 anuncio_id=anuncio_id, titulo=titulo)
 
    def listar_eventos(self):
        return executar("MATCH (e:Event) RETURN e.id AS id, e.name AS nome ORDER BY id")
 
    def listar_anuncios(self):
        return executar("MATCH (a:Advertisement) RETURN a.id AS id, a.title AS titulo ORDER BY id")
 
    def participar_evento(self, usuario_id, evento_id):
        consulta = """
        MATCH (u:User {id: $usuario_id}), (e:Event {id: $evento_id})
        MERGE (u)-[r:ATTENDS]->(e)
          ON CREATE SET r.timestamp = datetime()
        RETURN e.id AS id
        """
        return bool(executar(consulta, usuario_id=usuario_id, evento_id=evento_id))
 
    def ver_anuncio(self, usuario_id, anuncio_id):
        consulta = """
        MATCH (u:User {id: $usuario_id}), (a:Advertisement {id: $anuncio_id})
        MERGE (u)-[r:VIEWED]->(a)
        SET r.timestamp = datetime()
        RETURN a.id AS id
        """
        return bool(executar(consulta, usuario_id=usuario_id, anuncio_id=anuncio_id))