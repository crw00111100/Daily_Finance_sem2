"""
Step 1: Multi-source news fetching
Function: Fetch global news from RSS feeds
All RSS feeds are standardized to UTC timezone for consistent comparison
"""

import feedparser
import pandas as pd
from datetime import datetime, timedelta, timezone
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
    
    def _parse_rss_datetime(self, entry) -> datetime:
        """
        Parse datetime from RSS entry, always return UTC timezone-aware datetime
        
        Args:
            entry: RSS feed entry
            
        Returns:
            UTC timezone-aware datetime object
        """
        try:
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                return datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
            else:
                logger.warning(f"No date found for entry, using current UTC time")
                return datetime.now(timezone.utc)
        except Exception as e:
            logger.warning(f"Error parsing date: {e}, using current UTC time")
            return datetime.now(timezone.utc)
    
    def fetch_from_rss(self, url: str, source_name: str, 
                       category: str, hours_back: int = 24) -> List[Dict]:
        """
        Fetch news from a single RSS feed
        
        Args:
            url: RSS feed URL
            source_name: Name of the news source
            category: News category
            hours_back: Fetch news from the past N hours (UTC time)
            
        Returns:
            List of articles with UTC timestamps
        """
        articles = []
        
        now_utc = datetime.now(timezone.utc)
        cutoff_time = now_utc - timedelta(hours=hours_back)
        
        try:
            logger.info(f"Fetching from {source_name}...")
            feed = feedparser.parse(url)
            
            total_entries = len(feed.entries)
            logger.debug(f"Total entries in feed: {total_entries}")
            
            for entry in feed.entries:
                try:
                    pub_date = self._parse_rss_datetime(entry)
                    
                    if pub_date < cutoff_time:
                        logger.debug(
                            f"Filtered old article: {entry.title[:50]}... "
                            f"(Published: {pub_date.strftime('%Y-%m-%d %H:%M UTC')})"
                        )
                        continue
                    
                    article = {
                        'source': source_name,
                        'category': category,
                        'title': entry.title,
                        'description': entry.get('summary', ''),
                        'link': entry.link,
                        'published': pub_date.isoformat(),
                        'fetched_at': now_utc.isoformat()
                    }
                    articles.append(article)
                    
                except Exception as e:
                    logger.warning(f"Error parsing entry from {source_name}: {e}")
                    continue
            
            logger.info(
                f"✅ Fetched {len(articles)} articles from {source_name} "
                f"(out of {total_entries} total entries)"
            )
            
        except Exception as e:
            logger.error(f"❌ Error fetching {source_name}: {e}")
        
        return articles
    
    def fetch_all_sources(self, hours_back: int = 24) -> pd.DataFrame:
        """
        Fetch news from all configured sources
        
        Args:
            hours_back: Fetch news from the past N hours (UTC time)
            
        Returns:
            DataFrame containing all articles with UTC timestamps
        """
        all_articles = []
        
        start_time = datetime.now(timezone.utc)
        cutoff_time = start_time - timedelta(hours=hours_back)
        
        logger.info("=" * 80)
        logger.info("📰 NEWS FETCHING STARTED")
        logger.info("=" * 80)
        logger.info(f"🕐 Current time (UTC): {start_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
        logger.info(f"⏰ Cutoff time (UTC):  {cutoff_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
        logger.info(f"📅 Time window: Past {hours_back} hours")
        logger.info("=" * 80)
        
        for category_name, sources in self.config['rss_feeds'].items():
            logger.info(f"\n📁 Category: {category_name}")
            
            for source in sources:
                articles = self.fetch_from_rss(
                    url=source['url'],
                    source_name=source['name'],
                    category=source['category'],
                    hours_back=hours_back
                )
                all_articles.extend(articles)
        
        df = pd.DataFrame(all_articles)
        
        if not df.empty:
            original_count = len(df)
            df = df.drop_duplicates(subset=['title', 'link'], keep='first')
            duplicates_removed = original_count - len(df)
            
            logger.info("\n" + "=" * 80)
            logger.info("📊 FETCHING SUMMARY")
            logger.info("=" * 80)
            logger.info(f"✅ Total articles fetched: {len(df)}")
            if duplicates_removed > 0:
                logger.info(f"🗑️  Duplicates removed: {duplicates_removed}")
            logger.info("=" * 80)
        else:
            logger.warning("\n⚠️ WARNING: No articles fetched!")
        
        return df
    
    def save_raw_data(self, df: pd.DataFrame, output_dir: str = 'data/raw'):
        """
        Save raw data to disk with UTC timestamp
        
        Args:
            df: DataFrame containing articles
            output_dir: Directory to save the file
            
        Returns:
            Path to saved file
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        filename = f"news_raw_{timestamp}.json"
        filepath = Path(output_dir) / filename
        
        df.to_json(filepath, orient='records', indent=2, force_ascii=False)
        logger.info(f"💾 Raw data saved to: {filepath}")
        
        return filepath


def test_news_fetcher():
    """Test the news fetching functionality"""
    fetcher = NewsFetcher()
    
    news_df = fetcher.fetch_all_sources(hours_back=24)
    
    if news_df.empty:
        print("\n⚠️ No articles fetched. Try increasing hours_back parameter.")
        return None
    
    print("\n" + "=" * 80)
    print("📊 STATISTICS")
    print("=" * 80)
    print(f"Total articles: {len(news_df)}")
    
    print(f"\n📰 By source:")
    print(news_df['source'].value_counts())
    
    print(f"\n📁 By category:")
    print(news_df['category'].value_counts())
    
    print("\n" + "=" * 80)
    print("📰 SAMPLE ARTICLES (First 10)")
    print("=" * 80)
    sample_df = news_df[['source', 'title', 'published']].head(10)
    for idx, row in sample_df.iterrows():
        print(f"\n{idx + 1}. [{row['source']}]")
        print(f"   {row['title']}")
        print(f"   Published: {row['published']}")
    
    print("\n" + "=" * 80)
    filepath = fetcher.save_raw_data(news_df)
    print("=" * 80)
    
    return news_df


if __name__ == '__main__':
    test_news_fetcher()