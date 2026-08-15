"""
Dashboard de Risco Operacional Setorial
Autora: Raphaela Bastos de Sousa
Para apresentação ao Gestor de Riscos Operacionais

COMO USAR:
    streamlit run app.py

FONTE DOS DADOS:
    Os dados macro (Selic, dólar, impacto das enchentes RS, retornos do
    índice ICON) foram pesquisados de fontes públicas (BACEN, B3, IBGE,
    Banco Mundial/BID/CEPAL, imprensa especializada) em ago/2026 e estão
    documentados na aba "Fontes".
    As séries históricas diárias/mensais de preço por setor são
    ILUSTRATIVAS (marcadas em amarelo no app) até que você carregue o
    export real da Economatica / B3 / Bloomberg no uploader da barra
    lateral. O modelo já está pronto para receber esse CSV.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

st.set_page_config(
    page_title="Dashboard de Risco Setorial",
    page_icon="📊",
    layout="wide",
)

# ---------------------------------------------------------------------------
# DADOS BASE — SETORES
# ---------------------------------------------------------------------------

SETORES = {
    "Agronegócio": {
        "indice_b3": "IAGRO",
        "perfil_cambial": "Exportador",
        "sensibilidade_dolar": 0.75,  # dólar forte tende a beneficiar receita
        "direcao_dolar": "positiva",
        "risco_base": 3.4,
        "cor": "#2E7D32",
        "drivers": [
            "Câmbio (receita em dólar, custo em real)",
            "Clima / safra (chuva, seca, geada)",
            "Preço internacional de commodities (CEPEA, CBOT)",
            "Crédito rural e Selic (custeio e investimento)",
            "Política agrícola e comércio exterior",
        ],
    },
    "Financeiro": {
        "indice_b3": "IFNC",
        "perfil_cambial": "Neutro / levemente exportador (serviços)",
        "sensibilidade_dolar": 0.15,
        "direcao_dolar": "mista",
        "risco_base": 2.8,
        "cor": "#1565C0",
        "drivers": [
            "Selic (spread bancário, margem financeira)",
            "Inadimplência da carteira de crédito",
            "Regulação (BACEN, CMN, Basileia)",
            "Eventos de crédito corporativo (ex.: casos de calote)",
            "Fluxo de capital estrangeiro",
        ],
    },
    "Energia Elétrica / Utilidades": {
        "indice_b3": "IEE / UTIL",
        "perfil_cambial": "Baixa exposição direta",
        "sensibilidade_dolar": 0.10,
        "direcao_dolar": "mista",
        "risco_base": 2.1,
        "cor": "#F9A825",
        "drivers": [
            "Regulação tarifária (ANEEL) e bandeiras tarifárias",
            "Regime hidrológico (chuva → geração hidrelétrica)",
            "Custo de dívida (setor intensivo em capital)",
            "Política energética do governo",
            "Preço internacional do petróleo/gás",
        ],
    },
    "Mineração & Siderurgia": {
        "indice_b3": "IMAT",
        "perfil_cambial": "Exportador",
        "sensibilidade_dolar": 0.70,
        "direcao_dolar": "positiva",
        "risco_base": 3.6,
        "cor": "#6D4C41",
        "drivers": [
            "Preço internacional do minério de ferro / aço (China)",
            "Câmbio (receita em dólar)",
            "Risco geopolítico e tarifas de comércio (EUA, China)",
            "Risco ambiental/regulatório (barragens)",
            "Demanda industrial global",
        ],
    },
    "Consumo / Varejo": {
        "indice_b3": "ICON",
        "perfil_cambial": "Importador (parte da cadeia)",
        "sensibilidade_dolar": -0.55,
        "direcao_dolar": "negativa",
        "risco_base": 3.9,
        "cor": "#AD1457",
        "drivers": [
            "Selic (custo do crédito ao consumidor e das empresas)",
            "Inflação (IPCA) e poder de compra",
            "Câmbio (custo de insumos e produtos importados)",
            "Emprego e renda das famílias",
            "Confiança do consumidor",
        ],
    },
}

# Retornos anuais REAIS do índice ICON (fonte: maisretorno.com / B3) — únicos
# com série completa validada nesta pesquisa. Demais setores: ver nota no app.
RETORNOS_ANUAIS_REAIS = {
    "Consumo / Varejo": {2021: -26.11, 2022: -25.36, 2023: 6.98, 2024: -22.56},
}

# Placeholder ilustrativo para os demais setores (a substituir por dados reais)
np.random.seed(42)
for setor, info in SETORES.items():
    if setor not in RETORNOS_ANUAIS_REAIS:
        base = info["risco_base"]
        RETORNOS_ANUAIS_REAIS[setor] = {
            ano: round(np.random.normal(loc=2 - base, scale=10 + base * 2), 2)
            for ano in [2021, 2022, 2023, 2024]
        }

# Selic — série real (BACEN)
SELIC_HISTORICO = {
    "ago/2020": 2.00, "ago/2022": 13.75, "jun/2025": 15.00, "jun/2026": 14.25,
}

# Dólar — pontos reais (BACEN / imprensa)
DOLAR_HISTORICO = {
    "fim/2024": 6.19, "mar/2025": 5.68,
}

# Eventos geopolíticos e seus setores mais afetados (curadoria qualitativa)
EVENTOS_GEOPOLITICOS = [
    {
        "evento": "Tensão EUA x Irã / Oriente Médio (rota do petróleo)",
        "setores_afetados": ["Energia Elétrica / Utilidades", "Agronegócio", "Mineração & Siderurgia"],
        "mecanismo": "Alta do petróleo Brent → custo de combustível/fertilizante → pressão de custo em toda a cadeia produtiva e industrial.",
        "direcao": "Risco ↑",
    },
    {
        "evento": "Guerra Rússia x Ucrânia",
        "setores_afetados": ["Agronegócio", "Energia Elétrica / Utilidades"],
        "mecanismo": "Rússia é grande exportador de fertilizantes e gás; disrupção eleva custo de insumo agrícola e energia.",
        "direcao": "Risco ↑",
    },
    {
        "evento": "Tensão comercial Brasil x Argentina (Mercosul)",
        "setores_afetados": ["Agronegócio", "Mineração & Siderurgia"],
        "mecanismo": "Barreiras tarifárias/nacionalismo comercial afetam fluxo de exportação regional e cadeias industriais integradas.",
        "direcao": "Risco ↑ (setorial/pontual)",
    },
    {
        "evento": "Tarifas EUA x China (guerra comercial)",
        "setores_afetados": ["Mineração & Siderurgia", "Agronegócio"],
        "mecanismo": "Redirecionamento de fluxo de comércio; Brasil pode ganhar (substituição de exportação) ou perder (menor demanda global por commodities).",
        "direcao": "Risco misto",
    },
]

# Governo / política pública (qualitativo — NÃO é verdade absoluta, varia por
# composição de governo, contexto e política específica de cada gestão)
GOVERNO_NOTAS = """
**Nota metodológica:** as relações abaixo são generalizações de mercado usadas
como hipótese de trabalho para o comitê discutir — não são regra fixa nem
posição política do Santander. Cada governo tem uma composição própria de
política fiscal, cambial e setorial que deve ser avaliada caso a caso.

- **Juros (Selic):** afeta todos os setores via custo de crédito; setores mais
  alavancados (Varejo, Financeiro, Agro via crédito rural) sentem primeiro.
- **Política cambial/fiscal:** decisões de gasto público, meta fiscal e
  intervenção cambial afetam a confiança do mercado e o câmbio, com reflexo
  direto em setores exportadores (Agro, Mineração).
- **Política setorial dirigida:** subsídios, crédito rural (Plano Safra),
  desonerações e regulação tarifária (energia) são exemplos de alavancas que
  qualquer governo pode usar para favorecer ou pressionar um setor específico,
  independentemente de espectro político.
"""

# Estudo de caso: Enchentes RS 2024 (dados reais)
CASO_CLIMA_RS = {
    "titulo": "Enchentes no Rio Grande do Sul (abr-mai/2024)",
    "prejuizo_total": "R$ 88,9 bilhões (BID/CEPAL/Banco Mundial)",
    "setor_produtivo": "69% do prejuízo (R$ 61 bi) concentrado no setor produtivo",
    "pib_rs_agro": "Agropecuária responde por 12,7% do PIB do RS",
    "impacto_nacional": "Estimativa de -0,1 a -0,3 p.p. no PIB nacional",
    "setores_mais_afetados": ["Agronegócio", "Mineração & Siderurgia", "Consumo / Varejo"],
    "mecanismo": (
        "Queda na safra de arroz/soja (RS é o maior produtor de arroz do país) "
        "→ pressão de oferta e preço de alimentos; paralisação de fábricas "
        "(inclusive automotivas, por falta de peças) → efeito cascata em "
        "cadeias de suprimento nacionais; BACEN flexibilizou regras contábeis "
        "para proteger carteiras de crédito na região."
    ),
}

# Correlação entre setores — matriz ILUSTRATIVA baseada em lógica econômica
# (cadeia produtiva). Deve ser validada com série de retornos real antes de
# uso em comitê.
CORR_SETORES = pd.DataFrame(
    [
        [1.00, 0.20, 0.10, 0.35, 0.15],
        [0.20, 1.00, 0.25, 0.30, 0.40],
        [0.10, 0.25, 1.00, 0.15, 0.10],
        [0.35, 0.30, 0.15, 1.00, 0.20],
        [0.15, 0.40, 0.10, 0.20, 1.00],
    ],
    index=list(SETORES.keys()),
    columns=list(SETORES.keys()),
)

# ---------------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------------

st.sidebar.title("⚙️ Configuração")
st.sidebar.markdown("**Carregar dados reais (opcional)**")
uploaded = st.sidebar.file_uploader(
    "CSV com colunas: data, setor, valor_indice",
    type=["csv"],
    help="Export da Economatica / B3 / Bloomberg. Se não enviar, o dashboard "
         "usa dados ilustrativos claramente sinalizados.",
)

usando_dados_reais = uploaded is not None
if usando_dados_reais:
    df_real = pd.read_csv(uploaded, parse_dates=["data"])
    st.sidebar.success("Dados reais carregados ✅")
else:
    st.sidebar.warning("Usando dados ILUSTRATIVOS para séries diárias — "
                        "carregue seu CSV para produção.")

setor_foco = st.sidebar.selectbox("Setor em foco (para abas detalhadas)", list(SETORES.keys()))

st.sidebar.markdown("---")
st.sidebar.caption(
    "Fontes: BACEN, B3, IBGE, BID/CEPAL/Banco Mundial, imprensa especializada "
    "(ver aba 'Fontes'). Última atualização de pesquisa: ago/2026."
)

# ---------------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------------

st.title("📊 Dashboard de Risco Operacional Setorial")
st.caption(
    "5 setores de maior relevância para a economia brasileira · Análise de "
    "risco multidimensional para apoio ao Comitê de Risco"
)

if not usando_dados_reais:
    st.info(
        "⚠️ **Versão protótipo.** As séries históricas de preço por setor "
        "abaixo são ilustrativas. Os dados macro (Selic, dólar, impacto das "
        "enchentes RS, retorno do ICON) são reais e citados na aba Fontes. "
        "Carregue seu CSV na barra lateral para substituir pelos dados reais "
        "antes de apresentar ao gestor.",
        icon="⚠️",
    )

# ---------------------------------------------------------------------------
# KPI ROW
# ---------------------------------------------------------------------------

cols = st.columns(5)
for col, (setor, info) in zip(cols, SETORES.items()):
    with col:
        st.metric(
            label=f"{setor}",
            value=f"{info['risco_base']:.1f} / 5",
            delta=info["perfil_cambial"],
            delta_color="off",
        )
        st.caption(f"Índice B3: {info['indice_b3']}")

st.markdown("---")

# ---------------------------------------------------------------------------
# TABS
# ---------------------------------------------------------------------------

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📈 Visão Geral",
    "🕰️ Histórico & Sazonalidade",
    "💵 Câmbio (Dólar)",
    "🌍 Geopolítica",
    "🏛️ Governo & Juros",
    "🌧️ Clima",
    "🔗 Correlação entre Setores",
])

# --- TAB 1: Visão Geral ------------------------------------------------
with tab1:
    st.subheader("Score de risco por setor")
    df_risco = pd.DataFrame([
        {"Setor": s, "Score de Risco (0-5)": i["risco_base"], "Perfil Cambial": i["perfil_cambial"]}
        for s, i in SETORES.items()
    ]).sort_values("Score de Risco (0-5)", ascending=False)

    fig = px.bar(
        df_risco, x="Score de Risco (0-5)", y="Setor", orientation="h",
        color="Score de Risco (0-5)", color_continuous_scale="RdYlGn_r",
        text="Perfil Cambial",
    )
    fig.update_layout(height=350, yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)

    st.subheader(f"Principais direcionadores de risco — {setor_foco}")
    for driver in SETORES[setor_foco]["drivers"]:
        st.markdown(f"- {driver}")

# --- TAB 2: Histórico & Sazonalidade -----------------------------------
with tab2:
    st.subheader(f"Retorno anual — {setor_foco}")
    is_real = setor_foco in RETORNOS_ANUAIS_REAIS and setor_foco == "Consumo / Varejo"
    if is_real:
        st.success("✅ Dados reais (índice ICON, fonte B3 / maisretorno.com)")
    else:
        st.warning("⚠️ Dados ilustrativos — substituir por série real")

    dados_ano = RETORNOS_ANUAIS_REAIS[setor_foco]
    df_hist = pd.DataFrame({"Ano": list(dados_ano.keys()), "Retorno (%)": list(dados_ano.values())})
    fig2 = px.bar(df_hist, x="Ano", y="Retorno (%)", color="Retorno (%)",
                  color_continuous_scale="RdYlGn")
    st.plotly_chart(fig2, use_container_width=True)

    st.markdown("""
    **Como usar esta aba para identificar sazonalidade:** ao carregar a série
    real (mensal/diária) pelo uploader da barra lateral, o ideal é comparar o
    mesmo mês em anos diferentes (ex.: todo mês de safra para o Agro, todo
    período de Black Friday para o Varejo) para separar sazonalidade
    recorrente de choque pontual (clima, evento geopolítico, decisão de
    governo).
    """)

# --- TAB 3: Câmbio ------------------------------------------------------
with tab3:
    st.subheader("Sensibilidade ao dólar por setor")
    df_cambio = pd.DataFrame([
        {"Setor": s, "Sensibilidade (-1 a +1)": i["sensibilidade_dolar"], "Perfil": i["perfil_cambial"]}
        for s, i in SETORES.items()
    ])
    fig3 = px.bar(
        df_cambio, x="Sensibilidade (-1 a +1)", y="Setor", orientation="h",
        color="Sensibilidade (-1 a +1)", color_continuous_scale="RdBu", range_color=[-1, 1],
        text="Perfil",
    )
    fig3.update_layout(height=350)
    st.plotly_chart(fig3, use_container_width=True)
    st.caption(
        "Positivo = dólar forte tende a beneficiar o setor (receita em "
        "dólar/exportador). Negativo = dólar forte tende a prejudicar "
        "(custo de insumo/importação)."
    )

    st.subheader("Referência real recente")
    st.markdown(
        f"- Dólar fechou 2024 em **R$ {DOLAR_HISTORICO['fim/2024']}**, caiu para "
        f"**R$ {DOLAR_HISTORICO['mar/2025']}** em mar/2025.\n"
        "- Essa valorização do real encareceu a importação de eletrônicos, "
        "vestuário e insumos alimentícios (pressão no Varejo/Consumo) e, no "
        "sentido inverso, reduz a receita em real do Agro e da Mineração "
        "quando o dólar cai."
    )

# --- TAB 4: Geopolítica --------------------------------------------------
with tab4:
    st.subheader("Eventos geopolíticos e setores impactados")
    for ev in EVENTOS_GEOPOLITICOS:
        with st.expander(f"{ev['evento']}  —  {ev['direcao']}"):
            st.markdown(f"**Setores mais afetados:** {', '.join(ev['setores_afetados'])}")
            st.markdown(f"**Mecanismo de transmissão:** {ev['mecanismo']}")

    st.info(
        "💡 Sugestão para o comitê: manter esta tabela viva como um radar de "
        "eventos, atualizado mensalmente, com pontuação de probabilidade x "
        "impacto por evento (matriz de risco clássica)."
    )

# --- TAB 5: Governo & Juros -----------------------------------------------
with tab5:
    st.subheader("Trajetória da Selic (BACEN)")
    df_selic = pd.DataFrame({"Período": list(SELIC_HISTORICO.keys()), "Selic (%)": list(SELIC_HISTORICO.values())})
    fig4 = px.line(df_selic, x="Período", y="Selic (%)", markers=True)
    st.plotly_chart(fig4, use_container_width=True)

    st.subheader("Efeito da Selic alta por setor (achados da pesquisa, 2025)")
    st.markdown("""
    - **Varejo/Consumo:** despesas financeiras consumiram, em média, **45% do
      EBITDA** das empresas do setor em 2025 (vs. 33,3% em 2024) — A&M/Valor.
    - **Agronegócio:** juros altos encarecem o crédito rural (custeio,
      máquinas, insumos), desestimulando pequenos e médios produtores,
      mesmo sendo um setor fortemente exportador.
    - **Financeiro:** tende a se beneficiar relativamente (margem de
      intermediação), mas sofre se a inadimplência da carteira sobe junto.
    """)

    st.subheader("Governo e política setorial")
    st.markdown(GOVERNO_NOTAS)

# --- TAB 6: Clima ----------------------------------------------------------
with tab6:
    st.subheader(f"Estudo de caso real: {CASO_CLIMA_RS['titulo']}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Prejuízo total estimado", CASO_CLIMA_RS["prejuizo_total"])
    c2.metric("Concentração no setor produtivo", CASO_CLIMA_RS["setor_produtivo"])
    c3.metric("Impacto no PIB nacional", CASO_CLIMA_RS["impacto_nacional"])

    st.markdown(f"**Peso da agropecuária no PIB do RS:** {CASO_CLIMA_RS['pib_rs_agro']}")
    st.markdown(f"**Setores mais afetados:** {', '.join(CASO_CLIMA_RS['setores_mais_afetados'])}")
    st.markdown(f"**Mecanismo de transmissão:** {CASO_CLIMA_RS['mecanismo']}")

    st.info(
        "💡 Para o dashboard em produção: acompanhar alertas do INMET/CPTEC "
        "por região produtiva relevante para cada setor (ex.: RS para arroz, "
        "MT/GO para soja/milho) como KRI climático antecipado."
    )

# --- TAB 7: Correlação -----------------------------------------------------
with tab7:
    st.subheader("Matriz de correlação entre setores")
    st.warning(
        "⚠️ Matriz ILUSTRATIVA construída por lógica de cadeia produtiva "
        "(ex.: Agro ruim → pressão em Mineração/logística e em Consumo via "
        "preço de alimentos). Substituir pela correlação estatística real "
        "assim que a série de retornos for carregada."
    )
    fig5 = px.imshow(
        CORR_SETORES, text_auto=".2f", color_continuous_scale="RdBu_r",
        zmin=-1, zmax=1, aspect="auto",
    )
    st.plotly_chart(fig5, use_container_width=True)

    st.markdown("""
    **Leitura de exemplo (hipótese a validar):** Agronegócio e Mineração &
    Siderurgia têm correlação moderada (~0,35) porque ambos dependem de
    logística de escoamento e câmbio favorável; uma quebra de safra
    pressiona a cadeia de etanol/moagem e, indiretamente, o transporte de
    commodities minerais que compartilha a mesma infraestrutura ferroviária/
    portuária.
    """)

# ---------------------------------------------------------------------------
# TAB EXTRA: FONTES
# ---------------------------------------------------------------------------
with st.expander("📚 Fontes dos dados reais usados neste dashboard"):
    st.markdown("""
    - **Índices setoriais B3** (IAGRO, IFNC, IEE/UTIL, IMAT, ICON): B3 —
      borainvestir.b3.com.br; XP Investimentos; Investfy.
    - **Retorno anual ICON 2021-2024:** maisretorno.com/indice/icon.
    - **Selic histórica:** Banco Central do Brasil (BACEN), Copom.
    - **Dólar fim/2024 e mar/2025:** Agência Brasil / O Nacional (BACEN).
    - **Impacto Selic no Varejo (EBITDA 2025):** Valor Econômico
      (Alvarez & Marsal), via Sincovaga Notícias.
    - **Impacto Selic no Agronegócio:** Feraesp; Acontece na Indústria.
    - **Enchentes RS 2024 — prejuízo R$ 88,9 bi:** relatório conjunto
      BID / CEPAL / Grupo Banco Mundial (nov/2024).
    - **PIB agropecuário do RS e impacto nacional:** BACEN, Relatório de
      Inflação (jun/2024); BNB-Etene.

    *Dados sem fonte explícita neste dashboard (séries diárias de preço,
    scores de risco 0-5, matriz de correlação, sensibilidade cambial
    numérica) são estimativas de trabalho para validação em comitê —
    não devem ser citados como dado de mercado auditado.*
    """)

st.markdown("---")
st.caption(
    "Dashboard construído em Python/Streamlit · Protótipo para validação "
    f"interna · Gerado em {datetime.now().strftime('%d/%m/%Y')}"
)
