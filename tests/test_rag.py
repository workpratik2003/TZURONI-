import unittest
from database.vector_store import VectorStore
import os

class TestVectorStore(unittest.TestCase):
    def setUp(self):
        self.store = VectorStore(index_file='test_index.faiss', metadata_file='test_metadata.json')
        
    def tearDown(self):
        if os.path.exists('test_index.faiss'):
            os.remove('test_index.faiss')
        if os.path.exists('test_metadata.json'):
            os.remove('test_metadata.json')

    def test_add_and_search(self):
        mock_data = [
            {"channel": "TraderA", "url": "url1", "timestamp": "today", "transcript": "Reliance is extremely bullish today."},
            {"channel": "TraderB", "url": "url2", "timestamp": "today", "transcript": "Bank Nifty looks bearish and weak."}
        ]
        self.store.add_transcripts(mock_data)
        
        # Search for Reliance
        res1 = self.store.search("reliance bullish")
        self.assertEqual(len(res1), 2) # It will return 2, but the top should match Reliance
        self.assertEqual(res1[0]["channel"], "TraderA")
        
        # Search for Bank Nifty
        res2 = self.store.search("bank nifty bearish")
        self.assertEqual(res2[0]["channel"], "TraderB")

if __name__ == '__main__':
    unittest.main()
