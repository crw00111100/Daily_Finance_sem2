# tests/check_rss_timezones.py
import feedparser
from datetime import datetime
import json

def check_feed_timezone(url, name):
    """检查单个 RSS feed 的时区信息"""
    try:
        feed = feedparser.parse(url)
        if len(feed.entries) > 0:
            entry = feed.entries[0]
            
            # 获取原始时间字符串
            published_raw = entry.get('published', 'N/A')
            
            # 获取解析后的时间
            if hasattr(entry, 'published_parsed'):
                parsed_time = datetime(*entry.published_parsed[:6])
                
                return {
                    'name': name,
                    'status': 'OK',
                    'raw_time': published_raw,
                    'parsed_time': str(parsed_time),
                    'has_timezone': 'Z' in published_raw or '+' in published_raw or '-' in published_raw[-6:]
                }
        return {'name': name, 'status': 'No entries'}
    except Exception as e:
        return {'name': name, 'status': f'Error: {str(e)}'}

# 加载配置
with open('config/news_sources.json', 'r') as f:
    config = json.load(f)

print("=" * 80)
print("RSS FEED 时区检查报告")
print("=" * 80)

all_results = []

for category, sources in config['rss_feeds'].items():
    print(f"\n📁 {category}")
    print("-" * 80)
    
    for source in sources:
        result = check_feed_timezone(source['url'], source['name'])
        all_results.append(result)
        
        if result['status'] == 'OK':
            tz_indicator = "✅ 有时区" if result['has_timezone'] else "⚠️ 无时区"
            print(f"  {result['name']:30} | {tz_indicator}")
            print(f"    原始: {result['raw_time']}")
            print(f"    解析: {result['parsed_time']}")
        else:
            print(f"  {result['name']:30} | ❌ {result['status']}")

print("\n" + "=" * 80)
print("总结:")
with_tz = sum(1 for r in all_results if r.get('has_timezone'))
without_tz = sum(1 for r in all_results if r.get('has_timezone') == False)
print(f"✅ 带时区信息: {with_tz}")
print(f"⚠️ 不带时区信息: {without_tz}")
print("=" * 80)