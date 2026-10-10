# CrowdWisdomTrading AI Chat Bot & Market Analytics Platform

This repository hosts a full-stack **Market Data Analytics & Intelligence Platform** alongside an intelligent trading chatbot developed using the **Hermes Agent Framework**. 

## Features

### 📊 Market Analytics & Dashboard (v2.0 Upgrade)
- **Production Data Pipeline (`analytics/pipeline`)**: Clean, validate, and normalize NSE bulk & block deal data using idempotent PostgreSQL upserts (`ON CONFLICT DO NOTHING`).
- **Data Quality & Audit System**: Tracks ingestion metrics (accepted, rejected, deduped), handles missing values, and logs full source payloads for traceability.
- **Interactive Streamlit Dashboard (`analytics/app/app.py`)**: A rich, Power BI-alternative dashboard with dynamic Plotly charts, filters, and market KPIs.
- **LIVE vs SAMPLE Modes**: Safely toggle between live NSE market data or a synthetic sample dataset. The UI explicitly flags data sources so developers never confuse synthetic data with live trading signals.
- **Power BI DirectQuery Ready**: Included SQL Views (`analytics/sql/08_powerbi_views.sql`) formatted specifically for Power BI / Tableau reporting.
- **Jupyter EDA Notebook (`analytics/notebooks`)**: Built-in exploratory data analysis notebook to explore price distribution and missing data trends.

### 🤖 Chatbot Capabilities
- **NSE Deals Extraction:** Automatically fetches bulk and block deals from the NSE.
- **YouTube Transcript Scraping:** Uses the Apify platform to scrape transcripts of the newest Indian trading creator videos.
- **Closed Learning Loop:** Leverages the Hermes Agent framework to accept human feedback mid-conversation, self-improving its logic dynamically.
- **RAG Architecture:** Embeds and indexes video transcripts using `faiss-cpu` and `sentence-transformers`, mapping them locally to support factual citations.

## Prerequisites
1. Python 3.8+
2. **PostgreSQL 12+** (For the analytics database)
3. **APIFY_API_TOKEN**: Needed for the Apify scraping agent.
4. **OPENROUTER_API_KEY**: Needed for the LLaMA-based or Gemma-based text generation model.

## Installation

1. Clone this repository:
```bash
git clone <repository_url>
cd <repository_folder>
```

2. Create a virtual environment and install dependencies:
```bash
python -m venv venv
.\venv\Scripts\activate  # On macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

3. Configure your Environment Variables:
Copy `.env.template` to `.env` and fill in your keys:
```env
# API Keys
APIFY_API_TOKEN=your_apify_token_here
OPENROUTER_API_KEY=your_openrouter_api_key_here

# PostgreSQL Database config
POSTGRES_DB=trading_analytics
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_postgres_password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

# Pipeline config
USE_LIVE_NSE=false
SAMPLE_DATA_PATH=analytics/data/sample_nse_deals.csv
```

## Usage: Analytics Pipeline & Dashboard

### 1. Initialize Analytics Database & Schema
Run the SQL scripts in `analytics/sql/01_schema.sql` via pgAdmin, DBeaver, or psql to create the tables. All scripts use `IF NOT EXISTS` for safety.

### 2. Generate Synthetic Sample Data (Optional)
If you do not have live NSE access, you can generate 90-days of realistic, tagged synthetic data:
```bash
python analytics/data/generate_sample.py
```

### 3. Run Ingestion Pipeline
Ingest data to PostgreSQL (checks `.env` to determine `LIVE` vs `SAMPLE` mode):
```bash
python -c "from analytics.pipeline.ingest import run_ingestion, init_schema; from analytics.pipeline.db import init_schema, AnalyticsDB; init_schema(); run_ingestion()"
```

### 4. Launch Streamlit Dashboard
```bash
streamlit run analytics/app/app.py
```

## Usage: Chatbot Server
```bash
python main.py
```
*(To scrape new YouTube transcripts: `python main.py --scrape --max-videos 20`)*

## Running Tests

Verify local functionality for data parsers, RAG architecture, and the new analytics pipeline:
```bash
# Chatbot and RAG tests
python -m unittest tests/test_nse.py
python -m unittest tests/test_rag.py

# Analytics Pipeline Unit Tests
pytest tests/test_pipeline.py
```

## Project Structure
- `analytics/`: Market data pipeline, Streamlit app, SQL views, and Jupyter notebooks.
- `agents/`: Contains the Data, Sentiment, and Chatbot Agents.
- `infrastructure/`: Connectors to NSE (`nsepython`) and YouTube/Apify.
- `database/`: Vector Store implementation (FAISS).
- `tests/`: Unittest modules ensuring logic validity constraints are met.
