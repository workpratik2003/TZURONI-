import argparse
import sys
from dotenv import load_dotenv

def main():
    load_dotenv() # Loads API tokens from .env
    
    parser = argparse.ArgumentParser(description="CrowdWisdomTrading AI Chat Bot")
    parser.add_argument("--scrape", action="store_true", help="Run the Apify scraper and build the index before chat.")
    parser.add_argument("--max-videos", type=int, default=10, help="Max videos to scrape (default 10).")
    args = parser.parse_args()
    
    from agents.chat_agent import ChatbotAgent
    bot = ChatbotAgent()
    
    if args.scrape:
        print(f"Running scraper for max {args.max_videos} videos...")
        bot.populate_index(args.max_videos)
        
    # Start loop
    bot.chat_loop()

if __name__ == "__main__":
    main()
