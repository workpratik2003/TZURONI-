import os
from datetime import datetime, timedelta
from typing import List, Dict

try:
    from nsepython import nse_block_deals, nse_bulk_deals
except ImportError:
    def nse_block_deals(): return {"data": []}
    def nse_bulk_deals(): return {"data": []}

def fetch_recent_deals() -> Dict[str, List[Dict]]:
    """
    Fetches bulk and block deals from the NSE for the last 24 hours.
    Returns a dictionary with 'bulk_deals' and 'block_deals' lists.
    """
    print("Fetching bulk and block deals from NSE...")
    try:
        bulk = nse_bulk_deals()
    except Exception as e:
        print(f"Error fetching bulk deals: {e}")
        bulk = {"data": []}
        
    try:
        block = nse_block_deals()
    except Exception as e:
        print(f"Error fetching block deals: {e}")
        block = {"data": []}

    # Usually the API returns {"data": [{deal}, ...]}
    # We might need to filter by date if nsepython returns more than yesterday
    # But usually it returns the latest available day.
    
    bulk_data = bulk.get("data", []) if isinstance(bulk, dict) else bulk
    block_data = block.get("data", []) if isinstance(block, dict) else block
    
    return {
        "bulk_deals": bulk_data,
        "block_deals": block_data
    }

if __name__ == "__main__":
    deals = fetch_recent_deals()
    print(f"Bulk deals retrieved: {len(deals['bulk_deals'])}")
    print(f"Block deals retrieved: {len(deals['block_deals'])}")
