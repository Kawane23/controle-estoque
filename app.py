import streamlit as st
import pandas as pd
from datetime import datetime
import hmac
import hashlib

# ==========================================
# CONFIGURAÇÃO DA PÁGINA
# ==========================================

st.set_page_config(
    page_title="Controle de Estoque",
    layout="wide"
)

# ==========================================
# CONTROLE DE ACESSO
# ==========================================

if "usuario_logado" not in st.session_state:
    st.session_state.usuario_logado = None

if st.session_state.usuario_logado is None:

    st.title("🔐 Acesso ao Controle de Estoque")

    with st.form("form_login"):
        email = st.text_input("E-mail corporativo")
        senha = st.text_input("Senha", type="password")
        entrar = st.form_submit_button("Entrar")

    if entrar:
        email = email.strip().lower()
        senha_correta = False

        try:
            usuarios = st.secrets.get("usuarios", {})

            if email in usuarios:
                dados = usuarios[email]

                salt = bytes.fromhex(dados["salt"])
                hash_armazenado = bytes.fromhex(dados["hash"])

                hash_digitado = hashlib.pbkdf2_hmac(
                    "sha256",
                    senha.encode("utf-8"),
                    salt,
                    600000
                )

                senha_correta = hmac.compare_digest(
                    hash_digitado,
                    hash_armazenado
                )

        except (KeyError, ValueError, TypeError, FileNotFoundError):
            senha_correta = False

        if senha_correta:
            st.session_state.usuario_logado = email
            st.rerun()
        else:
            st.error("E-mail ou senha incorretos.")

    st.stop()

# ==========================================
# USUÁRIO LOGADO
# ==========================================

st.sidebar.write(
    f"👤 Usuário: {st.session_state.usuario_logado}"
)

if st.sidebar.button("Sair"):
    st.session_state.usuario_logado = None
    st.rerun()

# ==========================================
# TÍTULO DO APLICATIVO
# ==========================================

st.title("📦 Sistema de Controle de Estoque")

# ==========================================
# INICIALIZAÇÃO DO ESTOQUE
# ==========================================

if "meu_estoque" not in st.session_state:

    st.session_state.meu_estoque = pd.DataFrame(
        columns=[
            "Código",
            "Nome do Produto",
            "Total Entradas",
            "Última Entrada",
            "Total Saídas",
            "Última Saída",
            "Saldo em Estoque"
        ]
    )

# ==========================================
# HISTÓRICO DE MOVIMENTAÇÕES
# ==========================================

if "historico_estoque" not in st.session_state:

    st.session_state.historico_estoque = pd.DataFrame(
        columns=[
            "Data/Hora",
            "Código",
            "Produto",
            "Tipo de Operação",
            "Quantidade Movimentada"
        ]
    )

# ==========================================
# MENU LATERAL
# ==========================================

menu = st.sidebar.radio(
    "Navegação:",
    [
        "Ver Estoque",
        "Cadastrar Novo Produto",
        "Registrar Entrada / Saída",
        "Histórico de Movimentações",
        "Deletar Produto"
    ]
)

# ==========================================
# 1. VISUALIZAR ESTOQUE
# ==========================================

if menu == "Ver Estoque":

    st.header("Relatório Geral")

    if st.session_state.meu_estoque.empty:

        st.info(
            "Nenhum produto no sistema. "
            "Vá em 'Cadastrar Novo Produto' para começar!"
        )

    else:

        st.session_state.meu_estoque["Saldo em Estoque"] = (
            st.session_state.meu_estoque["Total Entradas"]
            - st.session_state.meu_estoque["Total Saídas"]
        )

        st.subheader("📊 Posição Atual do Estoque")

        ordem_colunas = [
            "Código",
            "Nome do Produto",
            "Total Entradas",
            "Última Entrada",
            "Total Saídas",
            "Última Saída",
            "Saldo em Estoque"
        ]

        st.dataframe(
            st.session_state.meu_estoque[ordem_colunas],
            use_container_width=True,
            hide_index=True
        )

# ==========================================
# 2. CADASTRAR NOVO PRODUTO
# ==========================================

elif menu == "Cadastrar Novo Produto":

    st.header("Cadastrar Novo Produto")

    col1, col2 = st.columns(2)

    with col1:
        codigo = st.text_input("Código do Produto")
        nome = st.text_input("Nome do Produto")

    with col2:
        qtd_inicial = st.number_input(
            "Quantidade Inicial",
            min_value=0,
            step=1
        )

    if st.button("Salvar Produto"):

        codigo = codigo.strip()
        nome = nome.strip()

        if codigo and nome:

            if codigo in st.session_state.meu_estoque["Código"].astype(str).values:

                st.error(
                    f"Erro: O Código '{codigo}' já está cadastrado!"
                )

            elif nome in st.session_state.meu_estoque["Nome do Produto"].values:

                st.error(
                    f"Erro: O Produto '{nome}' já está cadastrado!"
                )

            else:

                agora = datetime.now()

                agora_formatado = agora.strftime(
                    "%d/%m/%Y %H:%M"
                )

                data_aba = (
                    agora.strftime("%d/%m/%Y")
                    if qtd_inicial > 0
                    else "-"
                )

                novo_item = pd.DataFrame([{
                    "Código": codigo,
                    "Nome do Produto": nome,
                    "Total Entradas": qtd_inicial,
                    "Última Entrada": data_aba,
                    "Total Saídas": 0,
                    "Última Saída": "-",
                    "Saldo em Estoque": qtd_inicial
                }])

                st.session_state.meu_estoque = pd.concat(
                    [
                        st.session_state.meu_estoque,
                        novo_item
                    ],
                    ignore_index=True
                )

                if qtd_inicial > 0:

                    nova_linha_hist = pd.DataFrame([{
                        "Data/Hora": agora_formatado,
                        "Código": codigo,
                        "Produto": nome,
                        "Tipo de Operação": "Cadastro Inicial",
                        "Quantidade Movimentada": qtd_inicial
                    }])

                    st.session_state.historico_estoque = pd.concat(
                        [
                            st.session_state.historico_estoque,
                            nova_linha_hist
                        ],
                        ignore_index=True
                    )

                st.success(
                    f"Produto '{nome}' adicionado com sucesso!"
                )

        else:

            st.warning(
                "Por favor, preencha o Código e o Nome do produto."
            )

# ==========================================
# 3. REGISTRAR ENTRADA / SAÍDA
# ==========================================

elif menu == "Registrar Entrada / Saída":

    st.header("Movimentação de Estoque")

    if st.session_state.meu_estoque.empty:

        st.info(
            "Cadastre um produto primeiro para poder movimentá-lo."
        )

    else:

        opcoes = st.session_state.meu_estoque.apply(
            lambda r: f"{r['Código']} - {r['Nome do Produto']}",
            axis=1
        ).tolist()

        produto_sel = st.selectbox(
            "Selecione o Produto:",
            opcoes
        )

        codigo_sel = produto_sel.split(" - ")[0]

        idx = st.session_state.meu_estoque[
            st.session_state.meu_estoque["Código"] == codigo_sel
        ].index[0]

        nome_prod_sel = st.session_state.meu_estoque.at[
            idx,
            "Nome do Produto"
        ]

        tipo_mov = st.radio(
            "Tipo de Movimentação:",
            ["Entrada", "Baixa"]
        )

        quantidade_mov = st.number_input(
            "Quantidade",
            min_value=1,
            step=1
        )

        if st.button("Confirmar Movimentação"):

            entradas_atuais = st.session_state.meu_estoque.at[
                idx,
                "Total Entradas"
            ]

            saidas_atuais = st.session_state.meu_estoque.at[
                idx,
                "Total Saídas"
            ]

            saldo_atual = st.session_state.meu_estoque.at[
                idx,
                "Saldo em Estoque"
            ]

            agora = datetime.now()

            agora_formatado = agora.strftime(
                "%d/%m/%Y %H:%M"
            )

            data_aba = agora.strftime("%d/%m/%Y")

            if tipo_mov == "Entrada":

                st.session_state.meu_estoque.at[
                    idx,
                    "Total Entradas"
                ] = entradas_atuais + quantidade_mov

                st.session_state.meu_estoque.at[
                    idx,
                    "Última Entrada"
                ] = data_aba

                nova_linha_hist = pd.DataFrame([{
                    "Data/Hora": agora_formatado,
                    "Código": codigo_sel,
                    "Produto": nome_prod_sel,
                    "Tipo de Operação": "Entrada",
                    "Quantidade Movimentada": quantidade_mov
                }])

                st.session_state.historico_estoque = pd.concat(
                    [
                        st.session_state.historico_estoque,
                        nova_linha_hist
                    ],
                    ignore_index=True
                )

                st.success(
                    f"Registrada a entrada de {quantidade_mov} unidades."
                )

            else:

                if saldo_atual >= quantidade_mov:

                    st.session_state.meu_estoque.at[
                        idx,
                        "Total Saídas"
                    ] = saidas_atuais + quantidade_mov

                    st.session_state.meu_estoque.at[
                        idx,
                        "Última Saída"
                    ] = data_aba

                    nova_linha_hist = pd.DataFrame([{
                        "Data/Hora": agora_formatado,
                        "Código": codigo_sel,
                        "Produto": nome_prod_sel,
                        "Tipo de Operação": "Baixa",
                        "Quantidade Movimentada": quantidade_mov
                    }])

                    st.session_state.historico_estoque = pd.concat(
                        [
                            st.session_state.historico_estoque,
                            nova_linha_hist
                        ],
                        ignore_index=True
                    )

                    st.success(
                        f"Registrada a baixa de {quantidade_mov} unidades."
                    )

                else:

                    st.error(
                        "Operação negada! "
                        f"Saldo insuficiente "
                        f"(Disponível: {saldo_atual} unidades)."
                    )

# ==========================================
# 4. HISTÓRICO DE MOVIMENTAÇÕES
# ==========================================

elif menu == "Histórico de Movimentações":

    st.header("Histórico de Movimentações")

    st.subheader("📜 Extrato Detalhado")

    if st.session_state.historico_estoque.empty:

        st.info(
            "Nenhuma movimentação registrada no sistema ainda."
        )

    else:

        st.dataframe(
            st.session_state.historico_estoque.iloc[::-1],
            use_container_width=True,
            hide_index=True
        )

# ==========================================
# 5. DELETAR PRODUTO
# ==========================================

elif menu == "Deletar Produto":

    st.header("Excluir Produto do Sistema")

    if st.session_state.meu_estoque.empty:

        st.info("Nenhum produto cadastrado.")

    else:

        opcoes = st.session_state.meu_estoque.apply(
            lambda r: f"{r['Código']} - {r['Nome do Produto']}",
            axis=1
        ).tolist()

        produto_para_deletar = st.selectbox(
            "Selecione o produto para excluir:",
            opcoes
        )

        codigo_del = produto_para_deletar.split(" - ")[0]

        if st.button(
            "Excluir Permanentemente",
            type="primary"
        ):

            st.session_state.meu_estoque = (
                st.session_state.meu_estoque[
                    st.session_state.meu_estoque["Código"] != codigo_del
                ].reset_index(drop=True)
            )

            st.session_state.historico_estoque = (
                st.session_state.historico_estoque[
                    st.session_state.historico_estoque["Código"] != codigo_del
                ].reset_index(drop=True)
            )

            st.success(
                "Produto e histórico removidos com sucesso!"
            )
