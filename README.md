# X4Good

1. No Neo4j Desktop, inicie a instância e instale o plugin Graph Data Science.
2. `pip install -r requirements.txt`
3. coloque as credenciais em um arquivo `.env` no formato:
       .NEO4J_URI=bolt://localhost:7687
       NEO4J_USER=neo4j
       NEO4J_PASSWORD=senha
       NEO4J_DATABASE=db

4. Coloque o `covid19_tweets.csv` na raiz do projeto.
5. Rode:

       python -m app.banco   # testa a conexão
       python -m app.carga   # alimenta o banco e cria as comunidades
       python -m app.menu    # aplicação

Os relacionamentos são representados pelo diagrama abaixo:

![Diagrama de relacionamentos](diagrama_relacionamentos.jpg)

Os nomes das relações estão em inglês no código, igual no documento das requisições.