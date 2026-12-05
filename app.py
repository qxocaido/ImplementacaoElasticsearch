from elasticsearch import Elasticsearch
import streamlit as st
import psycopg2
import pandas as pd
import plotly.express as px

# Configuração da página
st.set_page_config(
    page_title="Dashboard de Vendas",
    page_icon="📊",
    layout="wide"
)

# Título
st.title("📊 Dashboard de Vendas")
st.write("Análise de vendas utilizando modelagem multidimensional.")

aba_olap, aba_nosql = st.tabs([
    "📊 Dashboard OLAP",
    "🗄️ Gerenciamento NoSQL"
])

# Conexão com o Postgres
def conectar_banco():
    return psycopg2.connect(
        host="localhost",
        database="starschema",
        user="postgres",
        password="postgres",
        port="5432"
    )

# Conexão com Elasticsearch
def conectar_elasticsearch():
    return Elasticsearch(
        "https://localhost:9200",
        basic_auth=("elastic", "6j0l1CbPorAeF=WMStXq"),
        verify_certs=False
    )

with aba_olap:
                try:

                    conexao = conectar_banco()
                    es = conectar_elasticsearch()

                    if es.ping():
                        st.success("Conectado ao Elasticsearch!")
                    else:
                        st.error("Falha na conexão com Elasticsearch!")

                    # Busca os anos disponíveis
                    anos = pd.read_sql_query("""
                        SELECT DISTINCT ano
                        FROM dim_tempo
                        ORDER BY ano
                    """, conexao)

                    # Filtro de ano
                    ano_selecionado = st.sidebar.selectbox(
                        "Selecione o ano:",
                        anos["ano"].tolist()
                    )

                    # Busca os dados das vendas
                    consulta = """
                        SELECT
                            v.venda_id,
                            v.quantidade,
                            v.valor_unitario,
                            v.valor_total,
                            p.nome AS produto,
                            p.categoria,
                            c.estado,
                            t.mes,
                            t.ano
                        FROM fato_vendas v
                        JOIN dim_produto p
                            ON v.produto_id = p.produto_id
                        JOIN dim_cliente c
                            ON v.cliente_id = c.cliente_id
                        JOIN dim_tempo t
                            ON v.tempo_id = t.tempo_id
                        WHERE t.ano = %s
                    """

                    df = pd.read_sql_query(
                        consulta,
                        conexao,
                        params=(ano_selecionado,)
                    )

                    conexao.close()

                    # Indicadores
                    faturamento = df["valor_total"].sum()
                    quantidade_vendas = df["venda_id"].nunique()
                    unidades_vendidas = df["quantidade"].sum()

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Faturamento total",
                        f"R$ {faturamento:,.2f}"
                    )

                    col2.metric(
                        "Quantidade de vendas",
                        quantidade_vendas
                    )

                    col3.metric(
                        "Unidades vendidas",
                        int(unidades_vendidas)
                    )

                    st.divider()

                    # Gráfico de faturamento mensal
                    st.subheader("Faturamento por mês")

                    mensal = df.groupby("mes")["valor_total"].sum().reset_index()

                    mensal["mes"] = mensal["mes"].map({
                        1: "Janeiro", 2: "Fevereiro",
                        3: "Março", 4: "Abril",
                        5: "Maio", 6: "Junho",
                        7: "Julho", 8: "Agosto",
                        9: "Setembro", 10: "Outubro",
                        11: "Novembro", 12: "Dezembro"
                    })

                    ordem_meses = [
                        "Janeiro", "Fevereiro", "Março",
                        "Abril", "Maio", "Junho",
                        "Julho", "Agosto", "Setembro",
                        "Outubro", "Novembro", "Dezembro"
                    ]

                    grafico_mensal = px.bar(
                        mensal,
                        x="mes",
                        y="valor_total",
                        category_orders={"mes": ordem_meses},
                        labels={
                            "mes": "Mês",
                            "valor_total": "Faturamento (R$)"
                        }
                    )

                    st.plotly_chart(grafico_mensal, use_container_width=True)

                    # Gráficos por categoria e estado
                    col4, col5 = st.columns(2)

                    with col4:
                        st.subheader("Faturamento por categoria")

                        categoria = df.groupby(
                            "categoria"
                        )["valor_total"].sum().reset_index()

                        grafico_categoria = px.pie(
                            categoria,
                            names="categoria",
                            values="valor_total",
                            hole=0.4
                        )

                        st.plotly_chart(
                            grafico_categoria,
                            use_container_width=True
                        )

                    with col5:
                        st.subheader("Faturamento por estado")

                        estado = df.groupby(
                            "estado"
                        )["valor_total"].sum().reset_index()

                        grafico_estado = px.bar(
                            estado,
                            x="estado",
                            y="valor_total",
                            labels={
                                "estado": "Estado",
                                "valor_total": "Faturamento (R$)"
                            }
                        )

                        st.plotly_chart(
                            grafico_estado,
                            use_container_width=True
                        )

                    # Ranking de produtos
                    st.subheader("Produtos mais vendidos")

                    produtos = df.groupby("produto").agg(
                        unidades_vendidas=("quantidade", "sum"),
                        faturamento=("valor_total", "sum")
                    ).reset_index()

                    produtos = produtos.sort_values(
                        by="unidades_vendidas",
                        ascending=False
                    )

                    st.dataframe(
                        produtos,
                        use_container_width=True,
                        hide_index=True
                    )

                except Exception as erro:
                    st.error(f"Erro ao carregar os dados: {erro}")

with aba_nosql:
    st.header("Gerenciamento NoSQL")

    st.write("Gerencie os produtos, clientes e vendas armazenados no Elasticsearch.")

    st.subheader("Cadastro de produtos")

    with st.form("form_produto"):

        nome = st.text_input("Nome do produto")

        categoria = st.text_input("Categoria")

        marca = st.text_input("Marca")

        preco = st.number_input(
            "Preço",
            min_value=0.0,
            step=0.01,
            format="%.2f"
        )

        cadastrar = st.form_submit_button("Cadastrar produto")

        if cadastrar:

            if nome and categoria and marca:

                es.index(
                    index="produtos",
                    document={
                        "nome": nome,
                        "categoria": categoria,
                        "marca": marca,
                        "preco": preco
                    },
                    refresh="wait_for"
                )

                st.success("Produto cadastrado com sucesso!")

            else:
                st.warning("Preencha todos os campos!")

        st.divider()

    st.subheader("Produtos cadastrados")

    es = conectar_elasticsearch()

    resposta = es.search(
        index="produtos",
        query={"match_all": {}},
        size=100
    )

    produtos = []

    for item in resposta["hits"]["hits"]:
        produto = item["_source"]
        produto["id"] = item["_id"]

        produtos.append(produto)

    if produtos:
        df_produtos = pd.DataFrame(produtos)

        st.dataframe(
            df_produtos,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Nenhum produto cadastrado.")

        st.divider()

    st.subheader("Atualizar produto")

    if produtos:

        opcoes = {
            f"{p['nome']} (ID: {p['id']})": p["id"]
            for p in produtos
        }

        produto_selecionado = st.selectbox(
            "Selecione o produto",
            options=list(opcoes.keys())
        )

        id_produto = opcoes[produto_selecionado]

        produto_atual = next(
            p for p in produtos if p["id"] == id_produto
        )

        with st.form("form_atualizar_produto"):

            novo_nome = st.text_input(
                "Nome",
                value=produto_atual["nome"]
            )

            nova_categoria = st.text_input(
                "Categoria",
                value=produto_atual["categoria"]
            )

            nova_marca = st.text_input(
                "Marca",
                value=produto_atual["marca"]
            )

            novo_preco = st.number_input(
                "Preço",
                min_value=0.0,
                value=float(produto_atual["preco"]),
                step=0.01,
                format="%.2f"
            )

            atualizar = st.form_submit_button("Salvar alterações")

            if atualizar:

                es.update(
                    index="produtos",
                    id=id_produto,
                    doc={
                        "nome": novo_nome,
                        "categoria": nova_categoria,
                        "marca": nova_marca,
                        "preco": novo_preco
                    },
                    refresh="wait_for"
                )

                st.success("Produto atualizado com sucesso!")
                st.rerun()

        st.divider()

    st.subheader("Excluir produto")

    if produtos:

        produto_excluir = st.selectbox(
            "Selecione o produto para excluir",
            options=list(opcoes.keys()),
            key="produto_excluir"
        )

        id_excluir = opcoes[produto_excluir]

        confirmar = st.button("Excluir produto")

        if confirmar:

            es.delete(
                index="produtos",
                id=id_excluir,
                refresh="wait_for"
            )

            st.success("Produto excluído com sucesso!")
            st.rerun()

    else:
        st.info("Não existem produtos para excluir.")

        st.divider()

#CRUD para CLIENTES

    st.subheader("Cadastro de clientes")

    with st.form("form_cliente"):

        nome = st.text_input("Nome do Cliente")

        cidade = st.text_input("Cidade do Cliente")

        estado = st.text_input("Estado do Cliente")

        email = st.text_input("Email do Cliente")    

        cadastrar = st.form_submit_button("Cadastrar cliente")

        if cadastrar:

            if nome and cidade and estado and email:

                es.index(
                    index="clientes",
                    document={
                        "nome": nome,
                        "cidade": cidade,
                        "estado": estado,
                        "email": email
                    },
                    refresh="wait_for"
                )

                st.success("Cliente cadastrado com sucesso!")

            else:
                st.warning("Preencha todos os campos!")

        st.divider()

    st.subheader("Clientes cadastrados")
    
    es = conectar_elasticsearch()
    
    resposta = es.search(
        index="clientes",
        query={"match_all": {}},
        size=100
    )
    
    clientes = []
    
    for item in resposta["hits"]["hits"]:
        cliente = item["_source"]
        cliente["id"] = item["_id"]
    
        clientes.append(cliente)
    
    if clientes:
        df_clientes = pd.DataFrame(clientes)
    
        st.dataframe(
            df_clientes,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Nenhum cliente cadastrado.")
    
        st.divider()

    st.subheader("Atualizar cliente")

    if clientes:

        opcoes = {
            f"{p['nome']} (ID: {p['id']})": p["id"]
            for p in clientes
        }

        cliente_selecionado = st.selectbox(
            "Selecione o cliente",
            options=list(opcoes.keys())
        )

        id_cliente = opcoes[cliente_selecionado]

        cliente_atual = next(
            p for p in clientes if p["id"] == id_cliente
        )

        with st.form("form_atualizar_cliente"):

            novo_nome = st.text_input(
                "Nome",
                value=cliente_atual["nome"]
            )

            nova_cidade = st.text_input(
                "Cidade",
                value=cliente_atual["cidade"]
            )

            nova_estado = st.text_input(
                "Estado",
                value=cliente_atual["estado"]
            )

            novo_email = st.text_input(
                "Email",
                value=cliente_atual["email"]
            )

            atualizar = st.form_submit_button("Salvar alterações")

            if atualizar:

                es.update(
                    index="clientes",
                    id=id_cliente,
                    doc={
                        "nome": novo_nome,
                        "cidade": nova_cidade,
                        "estado": nova_estado,
                        "email": novo_email
                    },
                    refresh="wait_for"
                )

                st.success("Cliente atualizado com sucesso!")
                st.rerun()

        st.divider()

    st.subheader("Excluir cliente")
    
    if clientes:
    
            cliente_excluir = st.selectbox(
                "Selecione o cliente para excluir",
                options=list(opcoes.keys()),
                key="cliente_excluir"
            )
    
            id_excluir = opcoes[cliente_excluir]
    
            confirmar = st.button("Excluir cliente")
    
            if confirmar:
    
                es.delete(
                    index="clientes",
                    id=id_excluir,
                    refresh="wait_for"
                )
    
                st.success("Cliente excluído com sucesso!")
                st.rerun()
    
    else:
            st.info("Não existem clientes para excluir.")
    

    st.divider()
    st.subheader("Gerenciamento de vendas")

    es = conectar_elasticsearch()

    # Recuperar produtos e clientes
    resposta_p = es.search(index="produtos", query={"match_all": {}}, size=100)
    resposta_c = es.search(index="clientes", query={"match_all": {}}, size=100)

    produtos = []
    clientes = []

    for item in resposta_p["hits"]["hits"]:
        produto = item["_source"]
        produto["id"] = item["_id"]
        produtos.append(produto)

    for item in resposta_c["hits"]["hits"]:
        cliente = item["_source"]
        cliente["id"] = item["_id"]
        clientes.append(cliente)

    # Criar opções dos produtos e clientes
    opcoesP = {
        f"{p['nome']} (ID: {p['id']})": p["id"]
        for p in produtos
    }

    opcoesC = {
        f"{c['nome']} (ID: {c['id']})": c["id"]
        for c in clientes
    }

    # CREATE - Cadastrar venda
    st.subheader("Cadastrar vendas")

    if produtos and clientes:

        with st.form("form_vendas"):

            produto = st.selectbox(
                "Selecione o produto",
                options=list(opcoesP.keys())
            )

            cliente = st.selectbox(
                "Selecione o cliente",
                options=list(opcoesC.keys())
            )

            quantidade = st.number_input(
                "Quantidade",
                min_value=1,
                step=1
            )

            data = st.date_input("Data da venda")

            cadastrar = st.form_submit_button("Cadastrar venda")

            if cadastrar:

                id_produto = opcoesP[produto]
                id_cliente = opcoesC[cliente]

                produto_atual = next(
                    p for p in produtos if p["id"] == id_produto
                )

                valor_total = produto_atual["preco"] * quantidade

                es.index(
                    index="vendas",
                    document={
                        "produto": produto_atual["nome"],
                        "produto_id": id_produto,
                        "cliente": cliente.split(" (ID:")[0],
                        "cliente_id": id_cliente,
                        "quantidade": quantidade,
                        "data": str(data),
                        "valor_total": valor_total
                    },
                    refresh="wait_for"
                )

                st.success("Venda cadastrada com sucesso!")
                st.rerun()

    else:
        st.warning("Cadastre produtos e clientes antes de registrar vendas.")

    st.divider()

    # READ - Listar vendas
    st.subheader("Vendas cadastradas")

    resposta_v = es.search(
        index="vendas",
        query={"match_all": {}},
        size=100
    )

    vendas = []

    for item in resposta_v["hits"]["hits"]:
        venda = item["_source"]
        venda["id"] = item["_id"]
        vendas.append(venda)

    if vendas:
        df_vendas = pd.DataFrame(vendas)

        st.dataframe(
            df_vendas,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Nenhuma venda cadastrada.")

    opcoesV = {
    f"Venda {v['id']} - {v['cliente']}": v["id"]
    for v in vendas
}

    # UPDATE - Atualizar venda
    st.divider()
    st.subheader("Atualizar venda")

    if vendas and produtos and clientes:

        opcoesV = {
            f"Venda {v['id']} - {v['cliente']}": v["id"]
            for v in vendas
        }

        venda_selecionada = st.selectbox(
            "Selecione a venda",
            options=list(opcoesV.keys()),
            key="venda_atualizar"
        )

        id_venda = opcoesV[venda_selecionada]

        venda_atual = next(
            v for v in vendas if v["id"] == id_venda
        )

        produto_atual = next(
            (p for p in produtos if p["id"] == venda_atual["produto_id"]),
            produtos[0]
        )

        cliente_atual = next(
            (c for c in clientes if c["id"] == venda_atual["cliente_id"]),
            clientes[0]
        )

        produto_original = f"{produto_atual['nome']} (ID: {produto_atual['id']})"
        cliente_original = f"{cliente_atual['nome']} (ID: {cliente_atual['id']})"

        with st.form("form_atualizar_venda"):

            novo_produto = st.selectbox(
                "Produto",
                options=list(opcoesP.keys()),
                index=list(opcoesP.keys()).index(produto_original)
            )

            novo_cliente = st.selectbox(
                "Cliente",
                options=list(opcoesC.keys()),
                index=list(opcoesC.keys()).index(cliente_original)
            )

            nova_quantidade = st.number_input(
                "Quantidade",
                min_value=1,
                value=int(venda_atual["quantidade"]),
                step=1
            )

            nova_data = st.date_input(
                "Data da venda",
                value=pd.to_datetime(venda_atual["data"]).date()
            )

            atualizar = st.form_submit_button("Salvar alterações")

            if atualizar:

                novo_id_produto = opcoesP[novo_produto]
                novo_id_cliente = opcoesC[novo_cliente]

                produto_escolhido = next(
                    p for p in produtos if p["id"] == novo_id_produto
                )

                novo_valor_total = produto_escolhido["preco"] * nova_quantidade

                es.update(
                    index="vendas",
                    id=id_venda,
                    doc={
                        "produto": produto_escolhido["nome"],
                        "produto_id": novo_id_produto,
                        "cliente": novo_cliente.split(" (ID:")[0],
                        "cliente_id": novo_id_cliente,
                        "quantidade": nova_quantidade,
                        "data": str(nova_data),
                        "valor_total": novo_valor_total
                    },
                    refresh="wait_for"
                )

                st.success("Venda atualizada com sucesso!")
                st.rerun()

    # DELETE - Excluir venda
    st.divider()
    st.subheader("Excluir venda")

    if vendas:

        venda_excluir = st.selectbox(
            "Selecione a venda para excluir",
            options=list(opcoesV.keys()),
            key="venda_excluir"
        )

        id_excluir = opcoesV[venda_excluir]

        if st.button("Excluir venda"):

            es.delete(
                index="vendas",
                id=id_excluir,
                refresh="wait_for"
            )

            st.success("Venda excluída com sucesso!")
            st.rerun()

    else:
        st.info("Não existem vendas para excluir.")
