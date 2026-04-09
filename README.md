# CrowdWisdomTrading AI Chat Bot

This repository hosts a backend Python project developed using the **Hermes Agent Framework**. It provides intelligent trading chatbot capabilities centered around Indian equity markets.

## Features
- **NSE Deals Extraction:** Automatically fetches bulk and block deals from the NSE over the last 24 hours.
- **YouTube Transcript Scraping:** Uses the Apify platform to discover and scrape transcripts of the newest Indian trading creator videos (e.g., "banknifty options trading", "reliance analysis").
- **Closed Learning Loop:** Leverages the Hermes Agent framework to accept human feedback mid-conversation, self-improving response style and data extraction format dynamically.
- **RAG Architecture:** Embeds and indexes video transcripts using `faiss-cpu` and `sentence-transformers`, mapping them locally to support factual citations.
- **Zero Hallucination Citations:** Cites sources rigidly using `[Channel @ Timestamp]` format, driven by an OpenRouter LLM.

## Prerequisites
1. Python 3.8+
2. **APIFY_API_TOKEN**: Needed for the Apify scraping agent.
3. **OPENROUTER_API_KEY**: Needed for the LLaMA-based or Gemma-based text generation model.

## Installation

1. Clone this repository (ensure `hermes-agent-code` submodule or cloned folder is present if you aren't using the PyPI version):
```bash
git clone <repository_url>
cd <repository_folder>
```

2. Create a virtual environment and install dependencies:
```bash
python -m venv venv
.\venv\Scripts\activate  # On macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

# IF hermes-agent isn't available on PyPI, install locally:
# pip install ./hermes-agent-code/hermes-agent-main
```

3. Configure your API Keys:
Copy `.env.template` to `.env` and fill in your keys:
```env
APIFY_API_TOKEN=your_apify_token_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

## Usage

```bash
python main.py
```
```bash
python main.py --scrape --max-videos 20
```

*Inside the Chat Interface:*
- Ask about market sentiment: `"What is the sentiment on HDFC Bank?"`
- Retrieve bulk/block trades: `"Are there any block deals for RELIANCE?"`
- Rate responses: The agent will explicitly ask via the `[Closed Learning Loop]` prompt. Rate `"good"` or `"bad"` and watch how the agent stores logic in its internal state.

## Running Tests

To verify local functionality for data parsers and RAG architecture:
```bash
python -m unittest tests/test_nse.py
python -m unittest tests/test_rag.py
```

## Project Structure
- `agents/`: Contains the Data, Sentiment, and Chatbot Agents.
- `infrastructure/`: Connectors to NSE (`nsepython`) and YouTube/Apify.
- `database/`: Vector Store implementation.
- `tests/`: Unittest modules ensuring logic validity constraints are met.
- `sample_outputs.md`: Detailed sample logs of interactions.
