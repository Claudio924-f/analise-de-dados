import streamlit as st
import pandas as pd
import plotly.express as px 
import plotly.graph_objects as go 
import os

CONAB_BLUE = '#0F558A'      
CONAB_GREEN = '#79B854'     
CONAB_LIGHT_BLUE = '#488FB7' 
CONAB_PALETTE = [CONAB_BLUE, CONAB_GREEN, CONAB_LIGHT_BLUE, '#B2CF65', '#2C7EBB', '#A0A0A0', '#009E73', '#D55E00']
CONAB_REF_COLOR = '#FF5733'

st.markdown(
    f"""
    <style>
    [data-testid="stSidebar"] {{
        background-color: {CONAB_BLUE}; 
    }}
    [data-testid="stSidebar"] * {{
        color: white !important;
    }}
    .main {{
        background-color: #FFFFFF; 
    }}
    
    h1 {{
        color: {CONAB_BLUE}; 
    }}
    h2, h3, h4 {{
        color: {CONAB_LIGHT_BLUE}; 
        border-bottom: 2px solid #E0E0E0;
        padding-bottom: 5px;
        margin-top: 20px;
    }}

    [data-testid="stSidebar"] .stSelectbox > div[data-baseweb="select"],
    [data-testid="stSidebar"] .stTextInput > div[data-baseweb="input"],
    [data-testid="stSidebar"] .stFileUploader > div:first-child {{
        background-color: white; 
        border: 1px solid #CCCCCC; 
    }}
    
    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] *,
    [data-testid="stSidebar"] .stTextInput input,
    [data-testid="stSidebar"] .stFileUploader span {{
        color: #1D1D1D !important;
    }}

    .st-emotion-cache-18ni9cb.ezrtsby2 {{
        color: {CONAB_BLUE};
    }}
    </style>
    """,
    unsafe_allow_html=True
)


st.set_page_config(page_title="Dashboard Conab", layout="wide")
st.title(f"🌾 Análise de Dados Agrícolas da CONAB")
st.markdown("Esta aplicação foi adaptada para analisar dados de produção e preços agrícolas da CONAB, com foco no Maranhão e estados vizinhos.")


st.sidebar.header("📁 Carregar Dados")
uploaded_file = st.sidebar.file_uploader("Faça upload do arquivo da CONAB (CSV)", type=["csv"])

if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file, sep=';', encoding='latin1')
    except Exception as e:
        st.error(f"Erro ao ler o arquivo CSV. Verifique o separador (deve ser ponto e vírgula ';') ou o formato do arquivo. Erro: {e}")
        st.stop()
    
    st.success("Arquivo carregado com sucesso!")
    
    st.subheader("🕵️ Verificação de Dados do Arquivo")
    st.write("Aqui estão as primeiras linhas do seu arquivo. Use esta informação para mapear as colunas corretamente no menu lateral.")
    st.dataframe(df.head(), use_container_width=True)
    st.write("---")
    st.write("**Colunas disponíveis:**")
    st.write(df.columns.tolist())
    st.write("---")

else:
    st.info("Por favor, faça upload de um arquivo CSV da CONAB para começar a análise.")
    st.stop()


cols = df.columns.tolist()

st.sidebar.markdown("---")
st.sidebar.header("⚙️ Mapear Colunas")
col_produto = st.sidebar.selectbox("Coluna de Produto (ex: 'Produto')", cols)
col_estado = st.sidebar.selectbox("Coluna de Estado (ex: 'UF' ou 'Estado')", cols)

col_data_input = st.sidebar.selectbox("Coluna de Período/Safra (ex: 'Ano' ou 'Safra Completa')", cols)

col_valor = st.sidebar.selectbox("Coluna de Valor (ex: 'Preço', 'Produção')", cols)

col_data = 'Periodo Consolidado'
col_mes_sazonal = 'Periodo Para Mediana'

try:
    if col_produto:
        df[col_produto] = df[col_produto].astype(str).str.strip()
    if col_estado:
        df[col_estado] = df[col_estado].astype(str).str.strip() 

    if col_valor:
        df[col_valor] = df[col_valor].astype(str).str.replace(',', '.', regex=True)
        df[col_valor] = pd.to_numeric(df[col_valor], errors='coerce')

    df[col_data] = df[col_data_input].astype(str).str.strip()
    df[col_mes_sazonal] = df[col_data].copy() 
        
except Exception as e:
    st.warning(f"Não foi possível processar as colunas. Verifique o mapeamento. Erro: {e}")
    st.stop()

df.dropna(subset=[col_produto, col_estado, col_data, col_valor], inplace=True)
st.code(f"Total de Linhas Válidas após a Limpeza: {len(df)}")


st.sidebar.markdown("---")
st.sidebar.header("🔍 Filtros de Análise")

periodos_unicos = sorted(df[col_data].unique(), reverse=True)
if not periodos_unicos:
    st.error("Nenhum período ou safra válido encontrado nos dados. Verifique o mapeamento da coluna de Período/Safra.")
    st.stop()
selected_periodo = st.sidebar.selectbox("Selecione o Período (Safra):", periodos_unicos)
df_filtered_by_periodo = df[df[col_data] == selected_periodo].copy() 

commodities = sorted(df[col_produto].unique())
selected_commodity = st.sidebar.selectbox("Escolha a Commodity:", commodities)

estados_unicos = sorted(df[col_estado].unique())
vizinhos_ma = ['MA', 'PI', 'PA', 'TO', 'CE', 'RN', 'PE', 'AL'] 

default_states_extended = [s for s in vizinhos_ma if s in estados_unicos] 
selected_states = st.sidebar.multiselect("Selecione os Estados para Comparar:", estados_unicos, default=default_states_extended)


st.header(f"Análise de {selected_commodity}")

st.subheader("📈 Variação do Valor por Período (todos os períodos)")
st.markdown(f"A linha tracejada **verde** representa a **Mediana do Valor** para cada Período/Safra que se repete nos dados. A linha pontilhada **vermelha alaranjada** é a **Média Geral** de {col_valor} de todos os dados filtrados.")

df_line_chart = df[
    (df[col_produto] == selected_commodity) &
    (df[col_estado].isin(selected_states))
].copy()

if df_line_chart.empty or len(selected_states) == 0:
    st.error("Nenhum dado encontrado para gerar o gráfico sazonal. Por favor, ajuste os filtros.")
    st.stop()
else:
    df_chart_data = df_line_chart.groupby([col_data, col_mes_sazonal, col_estado])[col_valor].sum().reset_index()
    df_chart_data = df_chart_data.sort_values(by=col_data)

    df_median_sazonal = df_chart_data.groupby(col_mes_sazonal)[col_valor].median().reset_index()
    df_median_sazonal.rename(columns={col_valor: 'Mediana Sazonal'}, inplace=True)
    
    media_geral = df_chart_data[col_valor].mean()
    media_geral_label = f"Média Geral: {media_geral:.2f}" 
    
    df_chart_data = pd.merge(df_chart_data, df_median_sazonal, on=col_mes_sazonal, how='left')
    
    fig_line = px.line(
        df_chart_data,
        x=col_data,
        y=col_valor,
        color=col_estado,
        title=f"Série Temporal de {col_valor} para {selected_commodity}",
        labels={
            col_data: "Período/Safra",
            col_valor: col_valor,
            col_estado: "Estado"
        },
        color_discrete_sequence=CONAB_PALETTE,
        template="plotly_white",
        line_shape='spline', 
        hover_data={col_data: True, col_estado: True, col_valor: ':.2f'}
    )
    
    median_trace_data = df_chart_data.drop_duplicates(subset=[col_data, 'Mediana Sazonal']).sort_values(col_data)
    
    fig_line.add_trace(
        go.Scatter(
            x=median_trace_data[col_data], 
            y=median_trace_data['Mediana Sazonal'], 
            mode='lines',
            name='Mediana por Período',
            line=dict(color='black', dash='dashdot', width=3),
            hoverinfo='name+y',
            hovertemplate=f"<b>Mediana por Período</b>: %{{y:.2f}}<extra></extra>"
        )
    )

    fig_line.add_hline(
        y=media_geral, 
        line_dash="dot", 
        line_color=CONAB_REF_COLOR, 
        line_width=2,
        annotation_text=media_geral_label,
        annotation_position="bottom right",
        annotation_font=dict(size=10, color=CONAB_REF_COLOR)
    )

    fig_line.update_traces(
        mode='lines+markers', 
        marker={'size': 6, 'opacity': 0.8},
        line={'width': 3}
    )
    fig_line.update_layout(
        xaxis_title="Período/Safra",
        yaxis_title=f"{col_valor}",
        title_font=dict(color=CONAB_BLUE, size=18),
        legend_title="Legenda",
        hovermode="x unified",
        xaxis=dict(
            tickangle=45,
            showgrid=True,
            gridcolor='lightgray'
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='#E0E0E0'
        ),
        margin=dict(l=40, r=40, t=80, b=80)
    )

    if 'MA' in selected_states:
        for i, trace in enumerate(fig_line.data):
            if trace.name == 'MA':
                fig_line.data[i].line.width = 5 
                fig_line.data[i].marker.color = 'red' 
                fig_line.data[i].marker.size = 10 
                break

    st.plotly_chart(fig_line, use_container_width=True)


st.subheader(f"📊 Análise de Pareto por Estado ({selected_periodo})")
st.markdown(f"**Análise de Pareto:** As barras mostram a Média de {col_valor} por estado. A linha **vermelha** mostra a **Porcentagem Acumulada**, identificando quais estados respondem pela maior parte do valor total.")

df_states_filtered_for_bar = df_filtered_by_periodo[
    (df_filtered_by_periodo[col_produto] == selected_commodity) &
    (df_filtered_by_periodo[col_estado].isin(selected_states))
].copy()

if not df_states_filtered_for_bar.empty:
    df_avg = df_states_filtered_for_bar.groupby(col_estado)[col_valor].mean().reset_index()
    df_avg = df_avg.sort_values(by=col_valor, ascending=False)
    
    df_avg['Total'] = df_avg[col_valor].sum()
    df_avg['Percentual'] = (df_avg[col_valor] / df_avg['Total'])
    df_avg['CumPct'] = df_avg['Percentual'].cumsum() * 100 

    fig_pareto = go.Figure()

    fig_pareto.add_trace(go.Bar(
        x=df_avg[col_estado],
        y=df_avg[col_valor],
        name=f'Média de {col_valor}',
        marker_color=CONAB_BLUE,
        opacity=0.9,
        hovertemplate=f"Estado: %{{x}}<br>Média {col_valor}: %{{y:.2f}}<extra></extra>",
        text=[f'{v:.2f}' for v in df_avg[col_valor]],
        textposition='outside'
    ))

    fig_pareto.add_trace(go.Scatter(
        x=df_avg[col_estado],
        y=df_avg['CumPct'],
        name='Acumulado (%)',
        mode='lines+markers+text',
        yaxis='y2', 
        line=dict(color=CONAB_REF_COLOR, width=4),
        marker=dict(size=8, color=CONAB_REF_COLOR),
        text=[f'{p:.1f}%' for p in df_avg['CumPct']],
        textposition='top center',
        hovertemplate="Estado: %{x}<br>Acumulado: %{y:.1f}%<extra></extra>"
    ))

    fig_pareto.update_layout(
        title=f"Análise de Pareto: Média de {col_valor} por Estado em {selected_periodo}",
        title_font=dict(color=CONAB_BLUE, size=18),
        xaxis_title="Estado (Ordenado pela Média)",
        hovermode="x unified",
        margin=dict(l=40, r=40, t=80, b=80),

        yaxis=dict(
            title=f"Média de {col_valor}",
            title_font=dict(color=CONAB_BLUE),
            tickfont=dict(color=CONAB_BLUE),
            showgrid=True,
            gridcolor='#E0E0E0'
        ),
        yaxis2=dict(
            title="Porcentagem Acumulada (%)", 
            title_font=dict(color=CONAB_REF_COLOR),
            tickfont=dict(color=CONAB_REF_COLOR),
            overlaying='y',
            side='right', 
            range=[0, 100], 
            dtick=20, 
            showgrid=False
        ),
        legend=dict(x=0.8, y=1.1, orientation="h")
    )

    fig_pareto.add_hline(
        y=80, 
        line_dash="dash", 
        line_color='gray', 
        line_width=1, 
        annotation_text="80% Acumulado", 
        annotation_position="right",
        yref='y2' 
    )
    
    st.plotly_chart(fig_pareto, use_container_width=True)
else:
    st.info("Nenhum dado encontrado para a sua seleção. Por favor, ajuste os filtros. (Certifique-se que o Período/Safra e a Commodity selecionados possuem dados nos Estados escolhidos.)")


st.subheader("📑 Dados Filtrados (Todos os Anos)")
if not df_line_chart.empty:
    st.dataframe(df_line_chart, use_container_width=True)
else:
    st.info("Nenhum dado para exibir na tabela.")