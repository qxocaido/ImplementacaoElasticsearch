
from elasticsearch import Elasticsearch

es = Elasticsearch(
    "https://localhost:9200",
    basic_auth=("elastic", "6j0l1CbPorAeF=WMStXq"),
    verify_certs=False
)

# Criar os índices
indices = ["produtos", "clientes", "vendas"]

for indice in indices:
    if not es.indices.exists(index=indice):
        es.indices.create(index=indice)
        print(f"Índice {indice} criado com sucesso!")
    else:
        print(f"Índice {indice} já existe!")

# Inserir produtos
es.index(index="produtos", id= "1", document={
    "nome": "Notebook",
    "categoria": "Eletrônicos",
    "marca": "Dell",
    "preco": 3500.00
})

# Inserir clientes
es.index(index="clientes", id= "1", document={
    "nome": "Carlos",
    "cidade": "João Pessoa",
    "estado": "PB",
    "email": "carlos@email.com"
})

# Inserir vendas
es.index(index="vendas", id= "3", document={
    "produto": "Notebook",
    "cliente": "Carlos",
    "quantidade": 2,
    "data": "2026-12-04",
    "valor_total": 7000.00
})

print("Documentos inseridos com sucesso!")

# Inserir produto com ID personalizado
es.index(index="produtos", id="2", document={
    "nome": "Mouse",
    "categoria": "Periféricos",
    "marca": "Logitech",
    "preco": 120.00
})

print("Produto inserido com ID personalizado!")

# Atualizar produto
resposta = es.update(index="produtos", id="2", doc={
    "preco": 150.00
}, refresh="wait_for")

print("Produto atualizado com sucesso!")
print(resposta)

es.update(index="vendas", id="3", doc={
    "quantidade": 3,
    "valor_total": 10500.00
}, refresh="wait_for")

print("Venda atualizada com sucesso!")

#Atulizando cliente
es.update(index="clientes", id="1", doc={
    "cidade": "Campina Grande"
}, refresh="wait_for")

print("Cliente atualizado com sucesso!")

# Consultar produtos
resultado = es.search(index="produtos", query={
    "match_all": {}
})

print("\n--- PRODUTOS ---")

resultado = es.search(index="vendas", query={
    "match_all": {}
})

print("\n--- VENDAS ---")

for documento in resultado["hits"]["hits"]:
    print(documento["_source"])


#Consultando clientes
for documento in resultado["hits"]["hits"]:
    print(documento["_source"])

resultado = es.search(index="clientes", query={
    "match_all": {}
})

print("\n--- CLIENTES ---")

for documento in resultado["hits"]["hits"]:
    print(documento["_source"])

#Deletamento de boomer
es.delete(index="clientes", id="1", refresh="wait_for")

print("Cliente excluído com sucesso!")

# Excluir produto
es.delete(index="produtos", id="1", refresh="wait_for")

print("Produto excluído com sucesso!")

# Consultar produtos novamente
resultado = es.search(index="produtos", query={
    "match_all": {}
})

print("\n--- PRODUTOS APÓS EXCLUSÃO ---")

for documento in resultado["hits"]["hits"]:
    print(documento["_source"])

es.delete(index="vendas", id="3", refresh="wait_for")

print("Venda excluída com sucesso!")