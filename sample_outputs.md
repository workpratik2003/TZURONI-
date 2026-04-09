# Sample Inputs / Outputs for CrowdWisdomTrading AI Chat Bot

Below is an example of the interaction flow with the AI Agent. Note that the Agent uses retrieving-augmented generation (RAG) based on YouTube transcripts of trading creators and live NSE bulk/block deal data.

## Running the Agent

Start the agent directly:
```bash
python main.py
```

If you haven't fetched current YouTube transcripts yet, run it with the scraping flag:
```bash
python main.py --scrape --max-videos 20
```

## Example 1: Basic NSE Data & Sentiment Query

**User:** What's the sentiment on RELIANCE? Any recent bulk deals?

**Context Retrieved (invisible to user):**
1. *Deals*: 1 Bulk Deal found for RELIANCE at 2900 on 2024-04-10.
2. *Transcripts*: "Reliance is showing strong bullish momentum after retail earnings. The block deals yesterday support this." [Trading Channel ABC @ 2024-04-10]

**Bot:** Based on the latest data from [Trading Channel ABC @ 2024-04-10], the sentiment on RELIANCE is strongly bullish, largely driven by momentum following their retail earnings. Additionally, there was a recent bulk deal involving RELIANCE at ₹2,900. Given the positive transcripts and institutional activity, the short-term outlook aligns with a bullish strategy.

## Example 2: Market Overview & RAG Memory

**User:** Why are people bullish on HDFC Bank?

**Context Retrieved:**
1. *Transcripts*: "Foreign inflows seem to be targeting HDFC Bank this week because of stable margins." [NSE Trader @ 2024-04-09]
2. *Transcripts*: "HDFC Bank has finally broken its 1500 resistance." [Options Guru @ 2024-04-10]

**Bot:** Creators are primarily bullish on HDFC Bank for two reasons:
1. **Foreign Inflows & Margins:** There is an anticipation of foreign inflows targeting the stock due to its stable margins [NSE Trader @ 2024-04-09].
2. **Technical Breakout:** HDFC Bank recently broke past its critical resistance level at ₹1,500 [Options Guru @ 2024-04-10]. 
This combination of fundamental stability and technical breakouts is driving the bullish sentiment.

## Example 3: Closed Learning Loop / Feedback

**User:** What are FIIs doing?

**Bot:** The data does not explicitly state the exact positions of FIIs today. However, there are discussions around HDFC Bank receiving foreign inflows [NSE Trader @ 2024-04-09].

**[Closed Learning Loop] Rate this response good/bad/skip:** bad

**Bot:** Registered feedback and updated internal state. 

*(Behind the scenes, the `HERMES AIAgent` adjusts its internal system tuning and memory embeddings based on the rating, refining its extraction and formatting limits for future interactions without requiring explicit re-prompting.)*
