import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go 
import os

CONAB_BLUE = '#0F558A'
CONAB_GREEN = '#79B854'
CONAB_LIGHT_BLUE = '#488FB7'
CONAB_PALETTE = [CONAB_BLUE, CONAB_GREEN, CONAB_LIGHT_BLUE, '#B2CF65', '#2C7EBB', '#A0A0A0', '#009E73', '#D55E00']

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
        background-color: white !important;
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

else:
    st.info("Por favor, faça upload de um arquivo CSV da CONAB para começar a análise.")
    st.stop()

cols = df.columns.tolist()

st.sidebar.markdown("---")
st.sidebar.header("⚙️ Mapear Colunas")
col_produto = st.sidebar.selectbox("Coluna de Produto (ex: 'Produto')", cols)
col_estado = st.sidebar.selectbox("Coluna de Estado (ex: 'UF' ou 'Estado')", cols)

col_ano = st.sidebar.selectbox("Coluna de Ano (ex: '2024')", cols)
col_mes = st.sidebar.selectbox("Coluna de Mês (ex: '10')", cols)
col_data_final = 'Periodo Completo'
col_valor = st.sidebar.selectbox("Coluna de Valor (ex: 'Preço', 'Produção')", cols)

try:
    if col_produto:
        df[col_produto] = df[col_produto].astype(str).str.strip()
    if col_estado:
        df[col_estado] = df[col_estado].astype(str).str.strip() 

    if col_valor:
        df[col_valor] = df[col_valor].astype(str).str.replace(',', '.', regex=True)
        df[col_valor] = pd.to_numeric(df[col_valor], errors='coerce')
    
    # Criando colunas numéricas de Ano e Mês para uso interno
    df['temp_ano_num'] = pd.to_numeric(df[col_ano].astype(str).str.split('.').str[0], errors='coerce')
    df['temp_mes_num'] = pd.to_numeric(df[col_mes].astype(str).str.split('.').str[0], errors='coerce')
    
    df['temp_ano_num'] = df['temp_ano_num'].apply(lambda x: x if 1900 < x < 3000 else None)
    
    temp_ano = df['temp_ano_num'].fillna(0).astype(int).astype(str).replace('0', 'XXXX')
    
    df['Mes Sazonal'] = df['temp_mes_num'].fillna(0).astype(int).astype(str).str.zfill(2).replace('00', 'XX')
    
    temp_mes = df['Mes Sazonal']

    df[col_data_final] = temp_ano + '/' + temp_mes
    
    df.drop(columns=['temp_ano_num', 'temp_mes_num'], inplace=True)

except Exception as e:
    st.warning(f"Não foi possível converter as colunas selecionadas. Verifique se as colunas {col_ano} e {col_mes} contêm números inteiros e se {col_valor} contém números válidos. Erro: {e}")
    st.stop()

col_data = col_data_final
col_ano_num_original = col_ano # Mantém a referência para a coluna original de Ano para o novo gráfico

df.dropna(subset=[col_produto, col_estado, col_data, col_valor], inplace=True)
st.code(f"Total de Linhas Válidas após a Limpeza: {len(df)}")


st.sidebar.markdown("---")
st.sidebar.header("🔍 Filtros de Análise")

periodos_unicos = sorted(df[col_data].unique(), reverse=True)
if not periodos_unicos:
    st.error("Erro: Coluna de 'Período/Safra' vazia.")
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

st.markdown("### 🐞 Verificação Rápida dos Filtros")
st.code(f"Produto Selecionado: {selected_commodity}")
st.code(f"Estados Selecionados: {selected_states}")
st.markdown("---")

# ====================================================================================
# GRÁFICO 1: SÉRIE TEMPORAL (GRÁFICO DE LINHA)
# ====================================================================================
st.subheader("📈 Variação Sazonal de Preço/Produção (todos os anos)")
st.markdown(f"A linha tracejada **verde** é a **Mediana Sazonal**. A linha pontilhada **vermelha alaranjada** é a **Média Geral** de {col_valor} de todos os dados filtrados.")

df_line_chart = df[
    (df[col_produto] == selected_commodity) &
    (df[col_estado].isin(selected_states))
].copy()

if df_line_chart.empty or len(selected_states) == 0:
    st.error(f"Nenhum dado encontrado para gerar o gráfico sazonal. Por favor, verifique se a commodity '{selected_commodity}' existe nos estados selecionados ({', '.join(selected_states or ['Nenhum selecionado'])}) para o período completo.")
    st.stop()
else:
    st.code(f"Linhas encontradas para o Gráfico Sazonal: {len(df_line_chart)}")
    
    df_chart_data = df_line_chart.groupby([col_data, 'Mes Sazonal', col_estado])[col_valor].sum().reset_index()
    df_chart_data = df_chart_data.sort_values(by=col_data)

    df_median_sazonal = df_chart_data.groupby('Mes Sazonal')[col_valor].median().reset_index()
    df_median_sazonal.rename(columns={col_valor: 'Mediana Sazonal'}, inplace=True)
    
    media_geral = df_chart_data[col_valor].mean()
    media_geral_label = f"Média Geral: {media_geral:.2f}" 
    
    df_chart_data = pd.merge(df_chart_data, df_median_sazonal, on='Mes Sazonal', how='left')
    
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
        hover_data={
            col_data: True,
            col_estado: True,
            col_valor: ':.2f' 
        }
    )
    
    median_trace_data = df_chart_data.drop_duplicates(subset=[col_data, 'Mediana Sazonal']).sort_values(col_data)
    
    fig_line.add_trace(
        go.Scatter(
            x=median_trace_data[col_data], 
            y=median_trace_data['Mediana Sazonal'], 
            mode='lines',
            name='Mediana Sazonal (por Mês)',
            line=dict(color='black', dash='dashdot', width=3),
            hoverinfo='name+y',
            hovertemplate=f"<b>Mediana Sazonal</b>: %{{y:.2f}}<extra></extra>"
        )
    )

    fig_line.add_hline(
        y=media_geral, 
        line_dash="dot", 
        line_color='#FF5733', 
        line_width=2,
        annotation_text=media_geral_label,
        annotation_position="bottom right",
        annotation_font=dict(size=10, color='#FF5733')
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

# ====================================================================================
# GRÁFICO 2: NOVO GRÁFICO DE VARIAÇÃO ANUAL POR ESTADO
# ====================================================================================
st.subheader("📈 Variação Anual Consolidada por Estado")
st.markdown(f"Média anual de **{col_valor}** para a **{selected_commodity}** em todos os estados selecionados.")

# Cria o DataFrame para o gráfico de barras anuais
df_annual = df_line_chart.copy()
# Extrai o ano do Período Completo (formato XXXX/XX)
df_annual['Ano'] = df_annual[col_data].str.split('/').str[0].replace('XXXX', 'N/D') 
df_annual = df_annual[df_annual['Ano'] != 'N/D']

if df_annual.empty:
    st.info("Não há dados de ano válidos para gerar o gráfico de variação anual.")
else:
    # Agrupa por Ano e Estado, calculando a média
    df_annual_grouped = df_annual.groupby(['Ano', col_estado])[col_valor].mean().reset_index()
    df_annual_grouped.rename(columns={col_valor: 'Média Anual'}, inplace=True)

    fig_annual_bar = px.bar(
        df_annual_grouped,
        x='Ano',
        y='Média Anual',
        color=col_estado,
        barmode='group', # Barras agrupadas para cada ano
        title=f"Média Anual de {col_valor} por Estado ({selected_commodity})",
        labels={'Média Anual': f"Média de {col_valor}", 'Ano': 'Ano'},
        color_discrete_sequence=CONAB_PALETTE,
        template="plotly_white",
        hover_data={'Média Anual': ':.2f', col_estado: True}
    )

    fig_annual_bar.update_layout(
        title_font=dict(color=CONAB_BLUE, size=18),
        xaxis_title="Ano",
        yaxis_title=f"Média Anual de {col_valor}",
        legend_title="Estado",
        hovermode="x unified",
        margin=dict(l=40, r=40, t=80, b=80)
    )
    
    st.plotly_chart(fig_annual_bar, use_container_width=True)


st.markdown("---")
# ====================================================================================
# PREPARAÇÃO E EXIBIÇÃO DOS GRÁFICOS DE BARRAS LADO A LADO (COLUNAS)
# ====================================================================================

# 1. Dados para o Pareto Chart
df_states_filtered_for_bar = df_filtered_by_periodo[
    (df_filtered_by_periodo[col_produto] == selected_commodity) &
    (df_filtered_by_periodo[col_estado].isin(selected_states))
].copy()

# Inicializa as figuras
fig_pareto = None
fig_bar_grouped = None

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
        opacity=0.8,
        hovertemplate=f"Estado: %{{x}}<br>Média {col_valor}: %{{y:.2f}}<extra></extra>"
    ))

    fig_pareto.add_trace(go.Scatter(
        x=df_avg[col_estado],
        y=df_avg['CumPct'],
        name='Acumulado (%)',
        mode='lines+markers+text',
        yaxis='y2', 
        line=dict(color='red', width=4),
        marker=dict(size=8),
        text=[f'{p:.1f}%' for p in df_avg['CumPct']],
        textposition='top center',
        hovertemplate="Estado: %{x}<br>Acumulado: %{y:.1f}%<extra></extra>"
    ))

    fig_pareto.update_layout(
        title=f"Análise de Pareto: Média de {col_valor} em {selected_periodo}",
        title_font_color=CONAB_BLUE,
        xaxis_title="Estado (Ordenado pela Média)",
        yaxis=dict(
            title=f"Média de {col_valor}",
            title_font=dict(color=CONAB_BLUE),
            tickfont=dict(color=CONAB_BLUE),
            showgrid=True
        ),
        yaxis2=dict(
            title="Porcentagem Acumulada (%)", 
            title_font=dict(color='red'),
            tickfont=dict(color='red'),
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

# 2. Dados para o Gráfico de Barras Agrupadas
recent_periods = sorted(df[col_data].unique(), reverse=True)[:3]
df_comparison = pd.DataFrame() 

if recent_periods:
    df_comparison = df[
        (df[col_produto] == selected_commodity) &
        (df[col_estado].isin(selected_states)) &
        (df[col_data].isin(recent_periods))
    ].copy()

    if not df_comparison.empty:
        df_grouped_comp = df_comparison.groupby([col_estado, col_data])[col_valor].mean().reset_index()
        df_grouped_comp.rename(columns={col_valor: 'Média de Valor'}, inplace=True)
        
        estado_order = df_grouped_comp.groupby(col_estado)['Média de Valor'].mean().sort_values(ascending=False).index.tolist()
        df_grouped_comp[col_estado] = pd.Categorical(df_grouped_comp[col_estado], categories=estado_order, ordered=True)
        df_grouped_comp.sort_values(by=[col_estado, col_data], inplace=True)

        color_map = {period: CONAB_PALETTE[i % len(CONAB_PALETTE)] for i, period in enumerate(recent_periods)}
        
        fig_bar_grouped = px.bar(
            df_grouped_comp,
            y=col_estado,             
            x='Média de Valor',       
            color=col_data,           
            orientation='h',          
            title=f"Média de {col_valor} por Estado nos Últimos 3 Períodos",
            labels={
                'Média de Valor': f"Média de {col_valor}",
                col_estado: "Estado",
                col_data: "Período/Safra"
            },
            color_discrete_map=color_map,
            template="plotly_white",
            hover_data={
                'Média de Valor': ':.2f',
                col_estado: False,
                col_data: True
            }
        )

        fig_bar_grouped.update_layout(
            title_font_color=CONAB_BLUE,
            xaxis_title=f"Média de {col_valor}",
            yaxis_title="Estado",
            legend_title="Período/Safra",
            yaxis={'categoryorder': 'total ascending'}, 
            margin=dict(l=40, r=40, t=80, b=40)
        )
        
        fig_bar_grouped.update_traces(
            texttemplate='%{x:.2f}', 
            textposition='outside',
            opacity=0.9
        )


# ====================================================================================
# PARTITIONAMENTO EM COLUNAS PARA OS GRÁFICOS DE BARRAS
# ====================================================================================
st.subheader("📊 Análises Comparativas por Estado")
st.markdown("---")

col1, col2 = st.columns(2)

# --- COLUNA 1: PARETO ---
with col1:
    st.markdown(f"**1. Análise de Pareto: Média de {col_valor} em {selected_periodo}**")
    st.markdown(f"As barras mostram a Média de {col_valor} por estado, e a linha vermelha é o percentual acumulado.")
    
    if fig_pareto is not None:
        st.plotly_chart(fig_pareto, use_container_width=True)
    else:
        st.info("Nenhum dado encontrado para a Análise de Pareto.")

# --- COLUNA 2: AGRUPADO HORIZONTAL ---
with col2:
    st.markdown(f"**2. Comparação da Média de {col_valor} nos Últimos 3 Períodos**")
    st.markdown("Barras horizontais agrupadas por período/safra para ver a tendência recente.")
    
    if not recent_periods:
        st.info("Não há períodos suficientes para comparação.")
    elif fig_bar_grouped is not None:
        st.plotly_chart(fig_bar_grouped, use_container_width=True)
    else:
        st.info("Nenhum dado encontrado para a comparação nos últimos períodos. Por favor, ajuste os filtros.")

st.markdown("---")
# ====================================================================================
# TABELA DE DADOS
# ====================================================================================
st.subheader("📑 Dados Filtrados (Todos os Anos)")
if not df_line_chart.empty:
    st.dataframe(df_line_chart, use_container_width=True)
else:
    st.info("Nenhum dado para exibir na tabela.")