import faiss
from sentence_transformers import SentenceTransformer
import pandas as pd
import numpy as np
import json
import os

class VectorStore:
    def __init__(self, model_name='all-MiniLM-L6-v2', index_file='vector_index.faiss', metadata_file='metadata.json'):
        # For simplicity and offline embedding, we use sentence-transformers
        self.encoder = SentenceTransformer(model_name)
        self.index_file = index_file
        self.metadata_file = metadata_file
        self.dimension = self.encoder.get_sentence_embedding_dimension()
        
        # In-memory mapping of doc_id to metadata
        self.metadata = []
        
        # Load index if it exists
        if os.path.exists(self.index_file):
            self.index = faiss.read_index(self.index_file)
            if os.path.exists(self.metadata_file):
                with open(self.metadata_file, 'r') as f:
                    self.metadata = json.load(f)
        else:
            self.index = faiss.IndexFlatL2(self.dimension)

    def _chunk_text(self, text: str, chunk_size=500, overlap=50) -> list:
        """
        Chunks text into rough word counts.
        """
        words = text.split()
        chunks = []
        i = 0
        while i < len(words):
            chunk = " ".join(words[i:i+chunk_size])
            chunks.append(chunk)
            i += (chunk_size - overlap)
        return chunks

    def add_transcripts(self, transcript_data: list):
        """
        transcript_data: list of dicts: {"url": ..., "channel": ..., "timestamp": ..., "transcript": ...}
        We chunk the transcripts and add them.
        """
        print(f"Adding {len(transcript_data)} transcript(s) to index...")
        texts = []
        meta = []
        
        for item in transcript_data:
            chunks = self._chunk_text(item.get("transcript", ""))
            for chunk in chunks:
                texts.append(chunk)
                meta.append({
                    "channel": item.get("channel"),
                    "url": item.get("url"),
                    "timestamp": item.get("timestamp"),
                    "text": chunk
                })
                
        if not texts:
            print("No new content to add.")
            return
            
        embeddings = self.encoder.encode(texts, convert_to_numpy=True)
        self.index.add(embeddings)
        self.metadata.extend(meta)
        
        # Save to disk
        faiss.write_index(self.index, self.index_file)
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f)
        print(f"Index now contains {self.index.ntotal} vectors.")

    def search(self, query: str, top_k: int = 5) -> list:
        if self.index.ntotal == 0:
            return []
            
        query_vector = self.encoder.encode([query], convert_to_numpy=True)
        distances, indices = self.index.search(query_vector, top_k)
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx == -1: # FAISS returns -1 if less than top_k items
                continue
            if idx < len(self.metadata):
                res = self.metadata[idx].copy()
                res["distance"] = float(distances[0][i])
                results.append(res)
        return results

if __name__ == "__main__":
    # Test vector store
    store = VectorStore()
    store.add_transcripts([
        {"channel": "Trading Channel ABC", "timestamp": "2024-04-10", "url": "http://x", "transcript": "Reliance is very bullish right now due to retail sector expansion."},
        {"channel": "NSE Trader", "timestamp": "2024-04-10", "url": "http://y", "transcript": "HDFC block deals imply foreign inflows."}
    ])
    res = store.search("sentiment on Reliance")
    print(res)
