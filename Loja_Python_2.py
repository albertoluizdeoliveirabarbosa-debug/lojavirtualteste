from datetime import datetime
import hashlib
import os
import urllib.parse
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Catálogo Digital", page_icon="🛍️", layout="centered")

# --- CONFIGURAÇÕES DA LOJA ---
NOME_LOJA = "Minha Loja Digital"
WHATSAPP_LOJA = "5511960599792"  # 55 + DDD + Número (apenas dígitos)
CHAVE_SECRETA = "LOJA2026"  # Senha interna para gerar o código antifraude
ARQUIVO_PLANILHA = "pedidos_loja.csv"

# --- LISTA DE PRODUTOS COM CATEGORIAS ---
PRODUTOS = [
    {
        "id": 1,
        "categoria": "Massas",
        "nome": "Massa no Box (Bolonhesa)",
        "preco": 24.90,
        "desc": "Penne artesanal ao molho bolonhesa 400g",
        "img": "https://picsum.photos",
    },
    {
        "id": 2,
        "categoria": "Salgados",
        "nome": "Coxinha de Frango com Catupiry",
        "preco": 8.50,
        "desc": "Massa crocante de batata, 150g",
        "img": "https://picsum.photos",
    },
    {
        "id": 3,
        "categoria": "Doces",
        "nome": "Brownie Recheado",
        "preco": 12.50,
        "desc": "Chocolate meio amargo com doce de leite",
        "img": "https://picsum.photos",
    },
    {
        "id": 4,
        "categoria": "Doces",
        "nome": "Doce Fit de Paçoca",
        "preco": 9.00,
        "desc": "Zero açúcar, pasta de amendoim integral",
        "img": "https://picsum.photos",
    },
    {
        "id": 5,
        "categoria": "Bebidas",
        "nome": "Refrigerante Lata 350ml",
        "preco": 6.00,
        "desc": "Coca-Cola ou Guaraná gelado",
        "img": "https://picsum.photos",
    },
]


# --- FUNÇÕES DE CONTROLE E PLANILHA ---
def salvar_pedido_planilha(dados_pedido):
  df_novo = pd.DataFrame([dados_pedido])
  if os.path.exists(ARQUIVO_PLANILHA):
    df_novo.to_csv(
        ARQUIVO_PLANILHA, mode="a", header=False, index=False, sep=";", encoding="utf-8-sig"
    )
  else:
    df_novo.to_csv(
        ARQUIVO_PLANILHA, mode="w", header=True, index=False, sep=";", encoding="utf-8-sig"
    )


def gerar_codigo_seguranca(lista_itens, total):
  texto_base = f"{lista_itens}|{total:.2f}|{CHAVE_SECRETA}"
  return hashlib.sha256(texto_base.encode()).hexdigest()[:6].upper()


# --- INTERFACE DO CATÁLOGO ---
st.title(f"🛍️ {NOME_LOJA}")
st.write("Navegue pelas categorias, monte seu pedido e envie pelo WhatsApp.")

# Extrai as categorias únicas na ordem em que aparecem
categorias = list(dict.fromkeys(p["categoria"] for p in PRODUTOS))
abas = st.tabs([f"📌 {cat}" for cat in categorias])

# Dicionário para guardar quantidades selecionadas em todas as abas
if "quantidades" not in st.session_state:
  st.session_state.quantidades = {}

# Renderiza os produtos dentro de cada aba de categoria
for aba, cat in zip(abas, categorias):
  with aba:
    produtos_cat = [p for p in PRODUTOS if p["categoria"] == cat]
    for prod in produtos_cat:
      col_img, col_info, col_qtd = st.columns([1.2, 2.5, 1.3])

      with col_img:
        st.image(prod["img"], use_container_width=True)

      with col_info:
        st.subheader(prod["nome"])
        st.caption(prod["desc"])
        st.markdown(f"**R$ {prod['preco']:.2f}**".replace(".", ","))

      with col_qtd:
        st.write("")
        qtd = st.number_input(
            "Qtd",
            min_value=0,
            max_value=50,
            value=st.session_state.quantidades.get(prod["id"], 0),
            step=1,
            key=f"input_{prod['id']}",
        )
        st.session_state.quantidades[prod["id"]] = qtd

      st.divider()

# --- CÁLCULO DO CARRINHO ---
carrinho = []
total_pedido = 0.0

for prod in PRODUTOS:
  qtd = st.session_state.quantidades.get(prod["id"], 0)
  if qtd > 0:
    subtotal = qtd * prod["preco"]
    total_pedido += subtotal
    carrinho.append(f"{qtd}x {prod['nome']} (R$ {subtotal:.2f})")

# --- RESUMO DO PEDIDO E FINALIZAÇÃO ---
st.header("🛒 Resumo do Pedido")

if total_pedido > 0:
  for item in carrinho:
    st.write(f"• {item}".replace(".", ","))

  st.subheader(f"Total: R$ {total_pedido:.2f}".replace(".", ","))

  nome_cliente = st.text_input("Seu Nome:*")
  endereco = st.text_input("Endereço de Entrega (ou escreva Retirada):")
  pagamento = st.selectbox(
      "Forma de Pagamento:", ["Pix", "Cartão na Entrega", "Dinheiro"]
  )

  # Botão para registrar na planilha antes de liberar o WhatsApp
  if st.button("✅ Confirmar Pedido", type="primary", use_container_width=True):
    if not nome_cliente.strip():
      st.warning("Por favor, digite seu nome antes de confirmar.")
    else:
      agora = datetime.now()
      protocolo = agora.strftime("%H%M%S")
      lista_texto = " | ".join(carrinho).replace(".", ",")
      codigo_antifraude = gerar_codigo_seguranca(lista_texto, total_pedido)

      # 1. Salva os dados reais na planilha do lojista
      registro = {
          "Protocolo": f"#{protocolo}",
          "Codigo_Validacao": codigo_antifraude,
          "Data_Hora": agora.strftime("%d/%m/%Y %H:%M:%S"),
          "Cliente": nome_cliente.strip(),
          "Endereco": endereco.strip() if endereco.strip() else "Retirada",
          "Pagamento": pagamento,
          "Itens": lista_texto,
          "Total_Real": f"{total_pedido:.2f}".replace(".", ","),
      }
      salvar_pedido_planilha(registro)

      # 2. Monta a mensagem para o WhatsApp com protocolo e trava antifraude

            # 2. Monta a mensagem para o WhatsApp
      lista_wpp = "\n".join([f"• {i}" for i in carrinho]).replace(".", ",")
      total_wpp = f"R$ {total_pedido:.2f}".replace(".", ",")

      mensagem = (
          f"*NOVO PEDIDO #{protocolo} - {NOME_LOJA}*\n"
          f"🔒 *Cód. Segurança:* {codigo_antifraude}\n\n"
          f"*Cliente:* {nome_cliente.strip()}\n"
          f"*Entrega:* {endereco.strip() if endereco.strip() else 'Retirada'}\n"
          f"*Pagamento:* {pagamento}\n\n"
          f"*Itens:*\n{lista_wpp}\n\n"
          f"*TOTAL: {total_wpp}*"
      )

      mensagem_url = urllib.parse.quote(mensagem)
      # Usar https://whatsapp.com força o roteamento limpo mesmo com aba aberta
      link_whatsapp = (
          f"https://wa.me/{WHATSAPP_LOJA}?text={mensagem_url}"
      )

      st.success(
          f"Pedido #{protocolo} registrado! Clique abaixo para abrir em nova aba:"
      )

      # Botão HTML estilizado que força abertura em nova aba isolada
      botao_html = f"""
      <a href="{link_whatsapp}" target="_blank" rel="noopener noreferrer" style="
          display: inline-block;
          width: 100%;
          padding: 12px 20px;
          background-color: #25D366;
          color: white;
          text-align: center;
          text-decoration: none;
          font-weight: bold;
          border-radius: 8px;
          font-size: 16px;
          box-sizing: border-box;">
          📲 Enviar Pedido no WhatsApp
      </a>
      """
      st.markdown(botao_html, unsafe_allow_html=True)

else:
  st.info("Seu carrinho está vazio. Escolha os itens nas abas acima.")

# --- ÁREA RESTRITA DO LOJISTA (NA BARRA LATERAL) ---
with st.sidebar:
  st.header("🔐 Área do Lojista")
  senha = st.text_input("Senha de acesso:", type="password")
  if senha == CHAVE_SECRETA:
    st.success("Acesso liberado!")
    if os.path.exists(ARQUIVO_PLANILHA):
      df_pedidos = pd.read_csv(ARQUIVO_PLANILHA, sep=";")
      st.write(f"**Total de pedidos:** {len(df_pedidos)}")
      st.dataframe(df_pedidos, use_container_width=True)

      # Botão para baixar a planilha no Excel
      with open(ARQUIVO_PLANILHA, "rb") as file:
        st.download_button(
            label="📥 Baixar Planilha (Excel/CSV)",
            data=file,
            file_name="controle_pedidos.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
      st.info("Nenhum pedido registrado ainda.")
