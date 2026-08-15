# Dashboard de Risco Operacional Setorial

## Como rodar

```bash
pip install -r requirements.txt
streamlit run app.py
```

Abre automaticamente no navegador em `http://localhost:8501`.

## Setores incluídos

| Setor | Índice B3 |
|---|---|
| Agronegócio | IAGRO |
| Financeiro | IFNC |
| Energia Elétrica / Utilidades | IEE / UTIL |
| Mineração & Siderurgia | IMAT |
| Consumo / Varejo | ICON |

## O que já está com dado real (pesquisado ago/2026)

- Retorno anual do índice ICON (2021-2024)
- Trajetória da Selic (BACEN)
- Cotação do dólar (fim 2024 / mar 2025)
- Impacto real das enchentes RS 2024 (BID/CEPAL/Banco Mundial)
- Efeito da Selic no EBITDA do varejo (A&M/Valor Econômico)

Todas as fontes estão listadas na aba **"Fontes"** dentro do próprio app.

## O que ainda é ilustrativo (sinalizado em amarelo no app)

- Séries históricas diárias/mensais de preço por setor (exceto ICON)
- Score de risco 0-5 por setor
- Sensibilidade cambial numérica
- Matriz de correlação entre setores

## Para colocar dados reais

Use o uploader na barra lateral do app com um CSV no formato:

```
data,setor,valor_indice
2024-01-31,Agronegócio,1050.23
```

Fontes recomendadas para puxar essa série: **Economatica** (provavelmente já
disponível no Santander), export direto da **B3** (site de índices), ou
**Bloomberg Terminal**.

## Próximos passos sugeridos

1. Validar os 5 setores com o gestor de riscos (são os mais representativos
   para a carteira de vocês? talvez valha trocar Consumo por Imobiliário,
   por exemplo, dependendo da exposição real da carteira).
2. Substituir a matriz de correlação ilustrativa por uma calculada com
   `pandas.DataFrame.corr()` em cima da série real de retornos.
3. Transformar os scores de risco 0-5 em um modelo de pontuação objetivo
   (ex.: média ponderada de KRIs: volatilidade histórica, exposição
   cambial, alavancagem setorial, sinistralidade climática).
4. Conectar a um pipeline de atualização automática (ex.: rodar via cron
   ou Power Automate puxando a API/arquivo da Economatica).
