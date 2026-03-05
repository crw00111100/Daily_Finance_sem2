import feedparser
from datetime import datetime

url = "https://finance.yahoo.com/news/rssindex"
print(f"Testing URL: {url}\n")

feed = feedparser.parse(url)

print(f"Feed status: {feed.get('status', 'N/A')}")
print(f"Feed version: {feed.get('version', 'N/A')}")
print(f"Total entries: {len(feed.entries)}\n")

if len(feed.entries) > 0:
    print("First entry details:")
    entry = feed.entries[0]
    print(f"Title: {entry.get('title', 'N/A')}")
    print(f"Link: {entry.get('link', 'N/A')}")
    print(f"Published: {entry.get('published', 'N/A')}")
    print(f"Has published_parsed: {hasattr(entry, 'published_parsed')}")
    print(f"Has updated_parsed: {hasattr(entry, 'updated_parsed')}")
else:
    print("⚠️ No entries found in feed!")