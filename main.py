import json
import plotly.graph_objects as go
import plotly.utils
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from data import get_stock_data, TICKERS

app = FastAPI()
templates = Jinja2Templates(directory="templates")

COLORS = {
    "PETR4.SA": "#009C3B",  # verde Petrobras
    "ITUB4.SA": "#003087",  # azul Itaú
    "VALE3.SA": "#005FAD",  # azul Vale
}


def build_charts(data):
    norm = data["normalized"]
    dates = norm["Date"]

    # --- Gráfico 1: Preço normalizado (base 100) ---
    fig_line = go.Figure()
    for ticker, name in TICKERS.items():
        fig_line.add_trace(go.Scatter(
            x=dates,
            y=norm[ticker],
            name=name,
            line=dict(color=COLORS[ticker], width=2),
            hovertemplate=f"<b>{name}</b><br>%{{x}}<br>Base 100: %{{y:.1f}}<extra></extra>",
        ))
    fig_line.update_layout(
        title="Evolução Comparativa (Base 100 = Jan/2025)",
        xaxis_title="Data",
        yaxis_title="Valor (base 100)",
        hovermode="x unified",
        legend=dict(orientation="h", y=-0.2),
        template="plotly_white",
        height=420,
    )

    # --- Gráfico 2: Retorno total em barras ---
    metrics = data["metrics"]
    fig_bar = go.Figure(go.Bar(
        x=[m["name"] for m in metrics],
        y=[m["total_return"] for m in metrics],
        marker_color=[COLORS[m["ticker"]] for m in metrics],
        text=[f"{m['total_return']:+.1f}%" for m in metrics],
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>Retorno: %{y:.2f}%<extra></extra>",
    ))
    fig_bar.update_layout(
        title="Retorno Total em 2025 (%)",
        yaxis_title="Retorno (%)",
        template="plotly_white",
        height=380,
        showlegend=False,
    )

    # --- Gráfico 3: Retornos mensais ---
    monthly = data["monthly"]
    months = [row["month"] for row in monthly]
    fig_monthly = go.Figure()
    for ticker, name in TICKERS.items():
        values = [row.get(ticker, 0) for row in monthly]
        fig_monthly.add_trace(go.Bar(
            name=name,
            x=months,
            y=values,
            marker_color=COLORS[ticker],
            hovertemplate=f"<b>{name}</b><br>%{{x}}<br>%{{y:.2f}}%<extra></extra>",
        ))
    fig_monthly.update_layout(
        title="Retornos Mensais (%)",
        barmode="group",
        xaxis_title="Mês",
        yaxis_title="Retorno (%)",
        legend=dict(orientation="h", y=-0.25),
        template="plotly_white",
        height=420,
    )

    encoder = plotly.utils.PlotlyJSONEncoder
    return {
        "line": json.dumps(fig_line, cls=encoder),
        "bar": json.dumps(fig_bar, cls=encoder),
        "monthly": json.dumps(fig_monthly, cls=encoder),
    }


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    data = get_stock_data()
    charts = build_charts(data)
    return templates.TemplateResponse("index.html", {
        "request": request,
        "metrics": data["metrics"],
        "charts": charts,
        "period": data["period"],
    })


@app.get("/api/data", response_class=JSONResponse)
def api_data():
    return get_stock_data()
