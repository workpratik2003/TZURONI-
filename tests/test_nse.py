import unittest
from unittest.mock import patch
from infrastructure.nse_client import fetch_recent_deals

class TestNSEClient(unittest.TestCase):
    @patch('infrastructure.nse_client.nse_bulk_deals')
    @patch('infrastructure.nse_client.nse_block_deals')
    def test_fetch_recent_deals(self, mock_block, mock_bulk):
        # Setup mock return values
        mock_bulk.return_value = {"data": [{"Symbol": "RELIANCE", "Quantity": "1000", "Trade Price": "2900"}]}
        mock_block.return_value = {"data": [{"Symbol": "HDFC", "Quantity": "500", "Trade Price": "1500"}]}
        
        deals = fetch_recent_deals()
        
        self.assertIn("bulk_deals", deals)
        self.assertIn("block_deals", deals)
        self.assertEqual(len(deals["bulk_deals"]), 1)
        self.assertEqual(deals["bulk_deals"][0]["Symbol"], "RELIANCE")

if __name__ == '__main__':
    unittest.main()
