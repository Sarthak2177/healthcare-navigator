"""
Apify Google Maps Hospital & Review Scraper
──────────────────────────────────────────
This script uses the Apify Google Maps Actor to extract hospital data
and rich patient reviews (which bypasses the 5-review limit of Google's official API).
This data acts as the "Multi-Source Intelligence" unstructured data for NLP processing.

Usage:
    python scrapers/apify_scraper.py --cities Pune Mumbai --queries "heart hospital" "multispecialty hospital"
"""

import os
import json
import argparse
from pathlib import Path
from dotenv import load_dotenv
from apify_client import ApifyClient

# Load env vars to get APIFY_API_TOKEN
load_dotenv(Path(__file__).parent.parent / ".env")

DATA_DIR = Path(__file__).parent.parent / "data"
OUTPUT_FILE = DATA_DIR / "apify_hospitals.json"

def run_apify_scraper(cities, queries, max_hospitals=20, max_reviews=20):
    """
    Run the Apify Google Maps Actor (nwua9Gu5YrADL7ZDj)
    """
    token = os.environ.get("APIFY_API_TOKEN")
    if not token or token == "your_apify_token_here":
        print("ERROR: APIFY_API_TOKEN not found in .env")
        return []

    client = ApifyClient(token)
    
    allItemResults = []
    
    for city in cities:
        for query in queries:
            print(f"🚀 Starting Apify scrape for '{query}' in {city}...")
            
            # Use searchStringsArray instead of locationQuery to ensure exact matches
            search_string = f"{query} in {city}, India"
            
            run_input = {
                "searchStringsArray": [search_string],
                "maxCrawledPlacesPerSearch": max_hospitals,
                "language": "en",
                "categoryFilterWords": [
                    "hospital", "clinic", "medical center", "general hospital", 
                    "heart hospital", "children's hospital", "maternity hospital", 
                    "private hospital", "specialized hospital"
                ],
                "searchMatching": "all",
                "includeWebResults": False,
                "scrapeReviewsPersonalData": False,
                "maxReviews": max_reviews,
                "reviewsSort": "newest",
                "reviewsOrigin": "all",
                "maxImages": 0,
                "scrapePlaceDetailPage": True, # To get detailed reviews
            }

            print(f"⏳ Waiting for Apify Actor to finish. This usually takes 2-5 minutes...")
            
            # Start the actor and wait for it to finish
            run = client.actor("nwua9Gu5YrADL7ZDj").call(run_input=run_input)
            
            dataset_id = run["defaultDatasetId"]
            print(f"✅ Scraping completed. Dataset ID: {dataset_id}")
            
            # Fetch results
            added = 0
            for item in client.dataset(dataset_id).iterate_items():
                
                # Transform data to match our schema
                hospital = {
                    "source": "apify_google_maps",
                    "name": item.get("title", ""),
                    "city": city.title(),
                    "address": item.get("address", ""),
                    "lat": item.get("location", {}).get("lat"),
                    "lng": item.get("location", {}).get("lng"),
                    "rating": item.get("totalScore", 0.0),
                    "review_count": item.get("reviewsCount", 0),
                    "google_place_id": item.get("placeId", ""),
                    "categories": item.get("categories", []),
                    # Extract up to `max_reviews` review texts for our NLP Sentiment Engine
                    "raw_reviews": [
                        rev.get("text") for rev in item.get("reviews", []) if rev.get("text")
                    ]
                }
                
                allItemResults.append(hospital)
                added += 1
                
            print(f"🏥 Added {added} hospitals from {city}.")

    # Save to JSON
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(allItemResults, f, indent=2, ensure_ascii=False)
        
    print(f"\n🎉 Successfully saved {len(allItemResults)} records to {OUTPUT_FILE}")
    print(f"Next Step: Use Groq LLM to process unstructured 'raw_reviews' into 'review_highlights' & sentiment scores!")
    
    return allItemResults

if __name__ == "__main__":
    parser = argparse.ArgumentParser("Apify Scraper")
    parser.add_argument("--cities", nargs="+", default=["Pune", "Nagpur"])
    parser.add_argument("--queries", nargs="+", default=["multispecialty hospital", "heart hospital", "cancer hospital"])
    
    args = parser.parse_args()
    
    run_apify_scraper(args.cities, args.queries, max_hospitals=10, max_reviews=20)
