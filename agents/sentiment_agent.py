from infrastructure.apify_scraper import scrape_youtube_transcripts
from database.vector_store import VectorStore
import os

class SentimentAgent:
    """
    Agent responsible for ingesting YouTube transcripts and mapping them.
    In a richer setup, this would also explicitly call an LLM to add a 'sentiment' tag.
    Here we rely on the RAG index and the final Chatbot LLM for sentiment extraction.
    """
    
    def __init__(self):
        self.name = "SentimentAgent"
        self.vector_store = VectorStore()

    def process_and_index_videos(self, max_videos=100):
        print(f"[{self.name}] Initiating video indexing pipeline...")
        # 1. Fetch transcripts
        transcripts_data = scrape_youtube_transcripts(max_videos)
        
        # 2. Index into Vector Store
        self.vector_store.add_transcripts(transcripts_data)
        return len(transcripts_data)

    def query_sentiment(self, entity: str) -> str:
        """
        Retrieves top RAG chunks discussing the entity.
        Returns a context string for the LLM to analyze the sentiment.
        """
        print(f"[{self.name}] Querying sentiment for {entity}...")
        results = self.vector_store.search(f"{entity} sentiment opinion prediction bullish bearish", top_k=5)
        
        if not results:
            return f"No recent transcript data found for {entity}."
            
        context = []
        for r in results:
            # We must cite sources! (timestamp + channel)
            source_tag = f"[{r.get('channel')} @ {r.get('timestamp')}]"
            context.append(f"{source_tag}: \"{r.get('text')}\"")
            
        return "\n\n".join(context)
