import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import io

# Configuración de página
st.set_page_config(page_title="MeLi Analytics Dark", layout="wide")

# --- ESTILO WHITE ON BLACK (CSS) ---
st.markdown("""
    <style>
    /* Fondo total negro y texto blanco */
    .stApp { 
        background-color: #000000; 
        color: #FFFFFF !important; 
    }
    
    /* Forzar color blanco en todos los textos, párrafos y labels */
    html, body, [class*="css"], .stMarkdown, p, label {
        font-family: 'Inter', sans-serif;
        color: #FFFFFF !important;
    }

    /* Sidebar en gris muy oscuro */
    [data-testid="stSidebar"] {
        background-color: #111111;
        border-right: 1px solid #333333;
    }
    [data-testid="stSidebar"] * {
        color: #FFFFFF !important;
    }

    /* Títulos destacados */
    h1, h2, h3 { 
        color: #FFFFFF !important; 
        font-weight: 800; 
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    /* Tarjetas de métricas: Fondo negro con borde blanco */
    div[data-testid="stMetric"] {
        background-color: #000000;
        border: 2px solid #FFFFFF;
        padding: 25px;
        border-radius: 0px;
    }
    div[data-testid="stMetricLabel"] { 
        font-size: 16px !important; 
        color: #AAAAAA !important; 
    }
    div[data-testid="stMetricValue"] { 
        font-size: 32px !important; 
        font-weight: 700 !important; 
        color: #FFFFFF !important; 
    }

    /* Input de números y tablas */
    .stNumberInput input {
        background-color: #111111 !important;
        color: #FFFFFF !important;
        border: 1px solid #FFFFFF !important;
    }
    
    /* Data Editor / Tabla */
    .stDataFrame {
        border: 1px solid #333333;
    }
    
    /* Línea divisoria blanca */
    hr {
        border: 0;
        border-top: 1px solid #FFFFFF;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🔳 ANALIZADOR DE RENTABILIDAD")
st.write("---")

# --- SIDEBAR ---
with st.sidebar:
    st.header("AJUSTES")
    tasa_iibb = st.number_input("Retención IIBB (%)", value=3.5, step=0.1) / 100
    imp_cheque = st.checkbox("Impuesto al Cheque (1.2%)", value=True)
    st.divider()
    st.write("Control de flujo de caja para Mercado Libre Argentina.")

# --- CARGA Y DETECCIÓN AUTOMÁTICA ---
file = st.file_uploader("📂 SUBIR REPORTE DE VENTAS", type=["xlsx", "csv"])

if file:
    def load_data(file):
        content = file.read()
        file.seek(0)
        if file.name.endswith('csv'):
            df_preview = pd.read_csv(io.BytesIO(content), nrows=20, header=None)
        else:
            df_preview = pd.read_excel(io.BytesIO(content), nrows=20, header=None)
        
        header_row = 0
        for i, row in df_preview.iterrows():
            if any("# de venta" in str(cell) for cell in row):
                header_row = i
                break
        
        file.seek(0)
        return pd.read_csv(file, skiprows=header_row) if file.name.endswith('csv') else pd.read_excel(file, skiprows=header_row)

    df = load_data(file)
    df.columns = [str(c).strip() for c in df.columns]

    # Columnas clave
    col_titulo, col_unidades, col_total_meli, col_precio_unit = 'Título de la publicación', 'Unidades', 'Total (ARS)', 'Precio unitario de venta de la publicación (ARS)'

    # --- ENTRADA DE DATOS ---
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.subheader("📦 COSTOS DE STOCK")
        prod_unicos = df[[col_titulo]].drop_duplicates()
        prod_unicos['Costo Unit. ($)'] = 0.0
        costos_stock = st.data_editor(prod_unicos, hide_index=True, use_container_width=True)

    with c2:
        st.subheader("📢 GASTOS GLOBALES")
        total_ads = st.number_input("Publicidad Mercado Ads ($)", min_value=0.0)
        total_log = st.number_input("Logística y Extras ($)", min_value=0.0)

    # --- CÁLCULOS ---
    df_final = df.merge(costos_stock, on=col_titulo)
    df_final['Fact_Bruta'] = df_final[col_precio_unit] * df_final[col_unidades]
    df_final['Meli_Fee'] = df_final['Fact_Bruta'] - df_final[col_total_meli]
    df_final['Imp_Ext'] = df_final['Fact_Bruta'] * (tasa_iibb + (0.012 if imp_cheque else 0))
    df_final['Stock_Cost'] = df_final['Costo Unit. ($)'] * df_final[col_unidades]

    # Totales
    f_total = df_final['Fact_Bruta'].sum()
    m_total = df_final['Meli_Fee'].sum()
    i_total = df_final['Imp_Ext'].sum()
    s_total = df_final['Stock_Cost'].sum()
    ganancia_neta = f_total - m_total - i_total - s_total - total_ads - total_log

    # --- DASHBOARD ---
    st.write("---")
    m_col1, m_col2 = st.columns(2)
    m_col1.metric("FACTURACIÓN TOTAL", f"$ {f_total:,.2f}")
    m_col2.metric("GANANCIA NETA REAL", f"$ {ganancia_neta:,.2f}")

    m_col3, m_col4, m_col5 = st.columns(3)
    m_col3.metric("PLATAFORMA", f"$ {m_total:,.2f}")
    m_col4.metric("IMPUESTOS", f"$ {i_total:,.2f}")
    m_col5.metric("COSTO STOCK", f"$ {s_total:,.2f}")

    # --- PLOTLY DARK MODE ---
    st.write("---")
    st.subheader("ESTRUCTURA DE COSTOS")
    
    labels = ['Ganancia Neta', 'Gastos MeLi', 'Impuestos', 'Costo Stock', 'Ads/Logística']
    values = [max(0, ganancia_neta), m_total, i_total, s_total, (total_ads + total_log)]
    
    # Colores: Blanco para Ganancia, Grises para el resto
    fig = go.Figure(data=[go.Pie(
        labels=labels, 
        values=values, 
        hole=.4,
        marker=dict(colors=['#FFFFFF', '#AAAAAA', '#777777', '#444444', '#222222'], 
                    line=dict(color='#000000', width=2)),
        textinfo='label+percent'
    )])
    
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color="white", size=14),
        showlegend=False
    )
    
    st.plotly_chart(fig, use_container_width=True)

    # Detalle final
    st.subheader("DETALLE POR PRODUCTO")
    st.dataframe(df_final[[col_titulo, col_unidades, 'Fact_Bruta', 'Stock_Cost']], use_container_width=True)