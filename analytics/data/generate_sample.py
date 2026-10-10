"""
analytics/data/generate_sample.py
──────────────────────────────────────────────────────────────────────────────
Generates a clearly-labelled, version-controlled sample NSE bulk/block deals
dataset for development and testing.

THIS IS SYNTHETIC DATA.  It is clearly labelled source_type=SAMPLE and must
never be presented as live market data.

Run once:
    python analytics/data/generate_sample.py
"""

import os
import random
from typing import Optional
import pandas as pd
from datetime import date, timedelta


random.seed(42)

SYMBOLS = [
    "RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS",
    "TATASTEEL", "AXISBANK", "KOTAKBANK", "SBIN", "WIPRO",
    "BAJFINANCE", "HDFC", "HINDUNILVR", "MARUTI", "LT",
    "SUNPHARMA", "ONGC", "BHARTIARTL", "TITAN", "ADANIENT",
]

CLIENTS = [
    "MORGAN STANLEY ASIA SINGAPORE PTE",
    "SOCIETE GENERALE",
    "GOLDMAN SACHS (INDIA) SECURITIES PVT LTD",
    "BNP PARIBAS FINANCIAL MARKETS",
    "LIC OF INDIA",
    "ICICI PRUDENTIAL MUTUAL FUND",
    "HDFC MUTUAL FUND",
    "AXIS MUTUAL FUND",
    "SBI MUTUAL FUND",
    "NOMURA SINGAPORE LIMITED",
    "CITIGROUP GLOBAL MARKETS INC",
    "DEUTSCHE BANK AG",
    "MACQUARIE CAPITAL (INDIA) PVT LTD",
    "FRANKLIN TEMPLETON MUTUAL FUND",
    "DSP MUTUAL FUND",
]

COMPANIES = {
    "RELIANCE":    "Reliance Industries Ltd",
    "HDFCBANK":    "HDFC Bank Ltd",
    "ICICIBANK":   "ICICI Bank Ltd",
    "INFY":        "Infosys Ltd",
    "TCS":         "Tata Consultancy Services Ltd",
    "TATASTEEL":   "Tata Steel Ltd",
    "AXISBANK":    "Axis Bank Ltd",
    "KOTAKBANK":   "Kotak Mahindra Bank Ltd",
    "SBIN":        "State Bank of India",
    "WIPRO":       "Wipro Ltd",
    "BAJFINANCE":  "Bajaj Finance Ltd",
    "HDFC":        "Housing Development Finance Corporation Ltd",
    "HINDUNILVR":  "Hindustan Unilever Ltd",
    "MARUTI":      "Maruti Suzuki India Ltd",
    "LT":          "Larsen & Toubro Ltd",
    "SUNPHARMA":   "Sun Pharmaceutical Industries Ltd",
    "ONGC":        "Oil & Natural Gas Corporation Ltd",
    "BHARTIARTL":  "Bharti Airtel Ltd",
    "TITAN":       "Titan Company Ltd",
    "ADANIENT":    "Adani Enterprises Ltd",
}

PRICE_RANGES = {
    "RELIANCE":   (2800, 3100),
    "HDFCBANK":   (1550, 1750),
    "ICICIBANK":  (1100, 1300),
    "INFY":       (1750, 2000),
    "TCS":        (3800, 4200),
    "TATASTEEL":  (140,  180),
    "AXISBANK":   (1050, 1200),
    "KOTAKBANK":  (1700, 1950),
    "SBIN":       (780,  900),
    "WIPRO":      (450,  560),
    "BAJFINANCE": (6500, 7500),
    "HDFC":       (2600, 2900),
    "HINDUNILVR": (2300, 2600),
    "MARUTI":     (10500, 12000),
    "LT":         (3200, 3800),
    "SUNPHARMA":  (1550, 1800),
    "ONGC":       (265,  320),
    "BHARTIARTL": (1400, 1700),
    "TITAN":      (3500, 4000),
    "ADANIENT":   (2800, 3500),
}


def generate_date_range(n_days: int = 90):
    end = date.today()
    start = end - timedelta(days=n_days)
    return [start + timedelta(days=i) for i in range(n_days + 1)
            if (start + timedelta(days=i)).weekday() < 5]  # weekdays only


def make_rows(n: int = 500) -> list:
    dates = generate_date_range(90)
    rows = []
    for _ in range(n):
        sym = random.choice(SYMBOLS)
        lo, hi = PRICE_RANGES[sym]
        price = round(random.uniform(lo, hi), 2)
        # Quantity varies by stock price to keep deal size realistic
        qty_base = max(500_000, int(5_000_000_000 / (price * 100)))
        qty = round(random.randint(qty_base // 2, qty_base * 2), -2)
        deal_type = random.choices(["BULK", "BLOCK"], weights=[0.55, 0.45])[0]
        tx = random.choices(["BUY", "SELL"], weights=[0.6, 0.4])[0]
        d = random.choice(dates)
        rows.append({
            "deal_type":        deal_type,
            "Symbol":           sym,
            "Security Name":    COMPANIES[sym],
            "Date":             d.strftime("%d-%b-%Y"),
            "Client Name":      random.choice(CLIENTS),
            "Buy/Sell":         tx,
            "Quantity Traded":  qty,
            "Trade Price / Wt Avg Price": price,
        })
    return rows


def generate_sample_dataset(output_path: Optional[str] = None, num_days: int = 90) -> pd.DataFrame:
    """Generate synthetic NSE deal dataset and save to CSV."""
    if output_path is None:
        output_dir = os.path.dirname(__file__)
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "sample_nse_deals.csv")

    rows = make_rows(500)
    df = pd.DataFrame(rows)
    df["source_type"] = "SAMPLE"
    df.to_csv(output_path, index=False)
    print(f"[SAMPLE DATA] Generated {len(df)} synthetic rows -> {output_path}")
    return df



if __name__ == "__main__":
    generate_sample_dataset()

