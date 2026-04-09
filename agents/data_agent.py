from infrastructure.nse_client import fetch_recent_deals

class DataAgent:
    """
    Agent responsible for gathering and formatting NSE trading deals.
    In a full Hermes implementation, this could be a `@skill` or a sub-agent.
    """
    
    def __init__(self):
        self.name = "DataAgent"
        self.deals_cache = None

    def refresh_data(self):
        """Fetches fresh data from NSE."""
        print(f"[{self.name}] Fetching NSE bulk and block deals...")
        self.deals_cache = fetch_recent_deals()
        return self.deals_cache

    def get_summary(self, symbol=None):
        """
        Returns a formatted summary of the deals, optionally filtered by symbol.
        """
        if not self.deals_cache:
            self.refresh_data()
            
        data = self.deals_cache
        res = []
        for deal_type in ["bulk_deals", "block_deals"]:
            deals = data.get(deal_type, [])
            if symbol:
                deals = [d for d in deals if symbol.upper() in str(d.get("Symbol", "")).upper()]
            
            res.append(f"--- {deal_type.replace('_', ' ').title()} ---")
            for d in deals[:10]: # Limit to 10 for summary
                res.append(f"{d.get('Date')} | {d.get('Symbol')} | Client: {d.get('Client Name')} | Qty: {d.get('Quantity')} | Price: {d.get('Trade Price')}")
            
            if not deals:
                res.append(f"No recent {deal_type.replace('_', ' ')} found" + (f" for {symbol}" if symbol else "") + ".")
                
        return "\n".join(res)
