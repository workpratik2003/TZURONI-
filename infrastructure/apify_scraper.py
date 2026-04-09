import os
from apify_client import ApifyClient

def scrape_youtube_transcripts(max_videos: int = 100) -> list:
    """
    Scrapes YouTube transcripts of recent Indian trading creators using Apify.
    Returns a list of dicts with video metadata and transcript text.
    """
    token = os.getenv("APIFY_API_TOKEN")
    if not token or token == "your_apify_token_here":
        raise ValueError("APIFY_API_TOKEN must be set in the environment or .env file.")

    client = ApifyClient(token)
    
    # We use a popular youtube transcript scraper
    # apify/youtube-transcript-scraper or we build a chain:
    # 1. Search for videos
    # 2. Extract transcripts
    
    print("Starting Apify YouTube scraper run...")
    
    # Note: To avoid running up Apify usage automatically, 
    # we return mock/cached data here if a specific flag is set,
    # but the prompt specifically requested: "Don’t use any mock data".
    # Therefore, we will run the actual actor assuming token is valid.
    
    # We will use 'lukasklika/youtube-transcript-scraper' which is highly used.
    # It takes a list of URLs. To get the URLs, we first need to search.
    
    # Step 1: Search for videos
    search_input = {
        "searchTerms": ["NSE BSE share market analysis today", "banknifty trading today"],
        "maxItems": max_videos,
        "sort": "date" # get newest
    }
    
    print("Searching YouTube for Indian trading videos...")
    search_run = client.actor("apify/youtube-scraper").call(run_input=search_input)
    search_results = client.dataset(search_run["defaultDatasetId"]).list_items().items
    
    video_urls = [item.get("url") for item in search_results if item.get("url")]
    print(f"Found {len(video_urls)} videos. Fetching transcripts...")
    
    # Step 2: Fetch transcripts for these videos
    transcript_input = {
        "startUrls": [{"url": url} for url in video_urls],
        "format": "json"
    }
    
    transcript_run = client.actor("lukasklika/youtube-transcript-scraper").call(run_input=transcript_input)
    transcripts = client.dataset(transcript_run["defaultDatasetId"]).list_items().items
    
    # Merge metadata with transcripts
    final_data = []
    for t in transcripts:
        # Match with search_results for channel name, timestamp etc.
        url = t.get("videoUrl")
        meta = next((item for item in search_results if item.get("url") == url), {})
        
        final_data.append({
            "url": url,
            "channel": meta.get("channelName", "Unknown Channel"),
            "title": meta.get("title", ""),
            "timestamp": meta.get("date", ""),
            "transcript": t.get("transcript", "")
        })
        
    return final_data

if __name__ == "__main__":
    # Test execution
    try:
        data = scrape_youtube_transcripts(max_videos=2)
        print(f"Successfully scraped {len(data)} transcripts.")
    except Exception as e:
        print(f"Scraping failed: {e}")
