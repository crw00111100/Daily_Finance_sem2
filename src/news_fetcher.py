# src/news_fetcher.py
"""
Step 1: Multi-source news fetching
Function: Fetch global news from RSS feeds
"""

import feedparser
import pandas as pd
from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import List, Dict
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NewsFetcher:
    def __init__(self, config_path: str = 'config/news_sources.json'):
        """Initialize the news fetcher"""
        self.config = self._load_config(config_path)
        self.articles = []
        
    def _load_config(self, config_path: str) -> dict:
        """Load the news source configuration"""
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def fetch_from_rss(self, url: str, source_name: str, 
                       category: str, hours_back: int = 24) -> List[Dict]:
        """
        Fetch news from a single RSS feed
        
        Args:
            url: RSS feed URL
            source_name: Name of the news source
            category: News category
            hours_back: Fetch news from the past N hours
            
        Returns:
            List of articles
        """
        articles = []
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        try:
            logger.info(f"Fetching from {source_name}...")
            feed = feedparser.parse(url)
            
            for entry in feed.entries:
                try:
                    # Parse publication date
                    if hasattr(entry, 'published_parsed'):
                        pub_date = datetime(*entry.published_parsed[:6])
                    elif hasattr(entry, 'updated_parsed'):
                        pub_date = datetime(*entry.updated_parsed[:6])
                    else:
                        pub_date = datetime.now()
                    
                    # Keep only recent articles
                    if pub_date >= cutoff_time:
                        article = {
                            'source': source_name,
                            'category': category,
                            'title': entry.title,
                            'description': entry.get('summary', ''),
                            'link': entry.link,
                            'published': pub_date.isoformat(),
                            'fetched_at': datetime.now().isoformat()
                        }
                        articles.append(article)
                        
                except Exception as e:
                    logger.warning(f"Error parsing entry: {e}")
                    continue
            
            logger.info(f"✅ Fetched {len(articles)} articles from {source_name}")
            
        except Exception as e:
            logger.error(f"❌ Error fetching {source_name}: {e}")
        
        return articles
    
    def fetch_all_sources(self, hours_back: int = 24) -> pd.DataFrame:
        """
        Fetch news from all configured sources
        
        Args:
            hours_back: Fetch news from the past N hours
            
        Returns:
            DataFrame containing all articles
        """
        all_articles = []
        
        # Iterate over all news source categories
        for category_name, sources in self.config['rss_feeds'].items():
            logger.info(f"\n📰 Fetching {category_name}...")
            
            for source in sources:
                articles = self.fetch_from_rss(
                    url=source['url'],
                    source_name=source['name'],
                    category=source['category'],
                    hours_back=hours_back
                )
                all_articles.extend(articles)
        
        # Convert to DataFrame
        df = pd.DataFrame(all_articles)
        
        # Remove duplicates (based on title and link)
        if not df.empty:
            df = df.drop_duplicates(subset=['title', 'link'], keep='first')
            logger.info(f"\n✅ Total articles fetched: {len(df)} (after deduplication)")
        else:
            logger.warning("⚠️ No articles fetched!")
        
        return df
    
    def save_raw_data(self, df: pd.DataFrame, output_dir: str = 'data/raw'):
        """Save raw data to disk"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"news_raw_{timestamp}.json"
        filepath = Path(output_dir) / filename
        
        df.to_json(filepath, orient='records', indent=2, force_ascii=False)
        logger.info(f"💾 Raw data saved to: {filepath}")
        
        return filepath


# ===== Quick test function =====
def test_news_fetcher():
    """Test the news fetching functionality"""
    fetcher = NewsFetcher()
    
    # Fetch news from the past 24 hours
    news_df = fetcher.fetch_all_sources(hours_back=24)
    
    # Display statistics
    print("\n📊 Statistics:")
    print(f"Total articles: {len(news_df)}")
    print(f"\nBy source:")
    print(news_df['source'].value_counts())
    print(f"\nBy category:")
    print(news_df['category'].value_counts())
    
    # Display sample articles
    print("\n📰 Sample articles:")
    print(news_df[['source', 'title', 'published']].head(10))
    
    # Save the data
    fetcher.save_raw_data(news_df)
    
    return news_df


if __name__ == '__main__':
    # Run this file directly to test
    test_news_fetcher()
