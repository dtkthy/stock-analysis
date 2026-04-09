import time
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import date

TICKERS = {
    "PETR4.SA": "Petrobras",
    "ITUB4.SA": "Itaú",
    "VALE3.SA": "Vale",
}

START = "2025-01-01"
END = date.today().isoformat()


def _download_with_retry(tickers, start, end, retries=3, delay=5):
    for attempt in range(retries):
        try:
            raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
            if not raw.empty:
                return raw
        except Exception:
            pass
        if attempt < retries - 1:
            time.sleep(delay)
    raise RuntimeError("Não foi possível obter dados do Yahoo Finance. Tente novamente em alguns instantes.")


def get_stock_data():
    raw = _download_with_retry(list(TICKERS.keys()), START, END)
    close = raw["Close"].dropna()

    metrics = []
    for ticker, name in TICKERS.items():
        prices = close[ticker].dropna()
        if prices.empty:
            continue

        total_return = ((prices.iloc[-1] / prices.iloc[0]) - 1) * 100
        daily_returns = prices.pct_change().dropna()
        volatility = daily_returns.std() * np.sqrt(252) * 100  # anualizada
        high = prices.max()
        low = prices.min()
        current = prices.iloc[-1]

        metrics.append({
            "ticker": ticker,
            "name": name,
            "total_return": round(float(total_return), 2),
            "volatility": round(float(volatility), 2),
            "high": round(float(high), 2),
            "low": round(float(low), 2),
            "current": round(float(current), 2),
        })

    # Normalizado base 100 para gráfico comparativo
    normalized = (close / close.iloc[0] * 100).reset_index()
    normalized["Date"] = normalized["Date"].dt.strftime("%Y-%m-%d")

    # Retornos mensais
    monthly = close.resample("ME").last().pct_change().dropna() * 100
    monthly.index = monthly.index.strftime("%Y-%m")

    return {
        "metrics": metrics,
        "normalized": normalized.to_dict(orient="list"),
        "monthly": monthly.reset_index().rename(columns={"Date": "month"}).to_dict(orient="records"),
        "tickers": TICKERS,
        "period": {"start": START, "end": END},
    }
