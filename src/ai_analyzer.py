import os
import sys

# 添加项目根目录到Python路径（无论从哪里运行都能找到config）
current_dir = os.path.dirname(os.path.abspath(__file__))  # src目录
project_root = os.path.dirname(current_dir)  # 项目根目录
if project_root not in sys.path:
    sys.path.insert(0, project_root)

print("Current working directory:", os.getcwd())
print("Project root:", project_root)
print("Python path:", sys.path[:3])  # 只显示前3个路径
"""
Step 2: AI-driven market impact analysis (using DeepSeek)
Purpose: Analyze potential market impact of news events
"""

import json
import logging
from typing import Dict, Optional
import time
from openai import OpenAI

from config.settings import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    AI_MODEL,
    AI_TEMPERATURE,
    AI_MAX_TOKENS
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MarketImpactAnalyzer:
    def __init__(self,
                 api_key: str = DEEPSEEK_API_KEY,
                 base_url: str = DEEPSEEK_BASE_URL,
                 model: str = AI_MODEL):
        """
        Initialize the AI analyzer (DeepSeek)
        
        Args:
            api_key: DeepSeek API key
            base_url: DeepSeek API base URL
            model: Model name to use
        """
        # DeepSeek uses an OpenAI-compatible interface
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )
        self.model = model
        
        logger.info(f"✅ Initialized MarketImpactAnalyzer with DeepSeek ({model})")
        
    def _create_analysis_prompt(self, title: str, description: str) -> str:
        """Create the analysis prompt"""
        prompt = f"""You are a professional financial analyst skilled at finding non-obvious links between global events and equity/commodity markets.

Please analyze the potential market impact of the following news event:

**News Title**: {title}

**News Summary**: {description}

Please respond in JSON format (must be valid JSON; do not include any markdown):
{{
    "is_market_relevant": true,
    "relevance_score": 8.5,
    "affected_sectors": ["Consumer Staples", "Commodities"],
    "affected_companies": ["Starbucks", "Nestle", "JDE Peet's"],
    "reasoning_chain": "Heavy rains in Brazil → Coffee regions damaged → Coffee production expected to fall by 15% → Global coffee prices rise → Cost pressure on chains like Starbucks → May push prices or compress margins",
    "impact_direction": "negative",
    "layman_explanation": "Your morning latte might get pricier—heavy rains in Brazil hit coffee plantations, reducing global supply and increasing costs for chains like Starbucks.",
    "confidence_level": "high"
}}

Analysis requirements:
1. **Find non-obvious connections**: prioritize supply-chain, commodity price, consumer behavior channels
   - Example: Brazil floods → coffee price → Starbucks margins
   - Example: Middle East conflict → oil transport → airline costs
   - Example: Typhoon → semiconductor plant downtime → chip shortages

2. **Scoring rubric** (relevance_score):
   - 9-10: Direct impact on large listed companies / major commodity markets
   - 7-8: Clear supply-chain impact or industry trend
   - 5-6: Indirect or localized market impact
   - 3-4: Theoretically connected but weak impact
   - 1-2: Almost no market impact

3. **Layman explanation**:
   - Avoid jargon such as "macro", "valuation", "beta"
   - Use everyday examples
   - Explain like talking to a friend

4. **Honest assessment**:
   - If truly unrelated to markets, mark `is_market_relevant: false`
   - Do not force a connection

5. **Affected entities**:
   - affected_sectors: use standard industry categories (e.g., "Technology", "Energy", "Healthcare")
   - affected_companies: list specific large public company names (e.g., "Apple", "Tesla")

Return only JSON and no other text or markdown."""
        
        return prompt
    
    def analyze_article(self, title: str, description: str, 
                       retry_count: int = 3) -> Optional[Dict]:
        """
        Analyze a single article's market impact
        
        Args:
            title: Article title
            description: Article description
            retry_count: Number of retries on failure
            
        Returns:
            Analysis result dict, or None on failure
        """
        prompt = self._create_analysis_prompt(title, description)
        
        for attempt in range(retry_count):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a professional market-analysis AI skilled at finding non-obvious market connections. Always return valid JSON only, without markdown."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=AI_TEMPERATURE,
                    max_tokens=AI_MAX_TOKENS
                )
                
                # Parse response
                result_text = response.choices[0].message.content
                
                # Clean possible markdown fences
                result_text = result_text.strip()
                if result_text.startswith('```json'):
                    result_text = result_text[7:]
                if result_text.startswith('```'):
                    result_text = result_text[3:]
                if result_text.endswith('```'):
                    result_text = result_text[:-3]
                result_text = result_text.strip()
                
                analysis = json.loads(result_text)
                
                # Verify required fields
                required_fields = ['is_market_relevant', 'relevance_score']
                if all(field in analysis for field in required_fields):
                    return analysis
                else:
                    logger.warning(f"Missing required fields in response: {analysis}")
                    
            except json.JSONDecodeError as e:
                logger.error(f"JSON parsing error (attempt {attempt + 1}/{retry_count}): {e}")
                logger.error(f"Raw response: {result_text[:200]}...")
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"API error (attempt {attempt + 1}/{retry_count}): {e}")
                time.sleep(2)
        
        logger.error(f"Failed to analyze article after {retry_count} attempts")
        return None
    
    def batch_analyze(self, news_df, save_progress: bool = True, 
                     max_articles: int = None) -> list:
        """
        Batch analyze news articles
        
        Args:
            news_df: DataFrame of news
            save_progress: Whether to save intermediate progress
            max_articles: Max number of articles to analyze (for testing)
            
        Returns:
            List of analysis results
        """
        results = []
        
        # Limit number of articles if specified
        if max_articles:
            news_df = news_df.head(max_articles)
        
        total = len(news_df)
        logger.info(f"🤖 Starting AI analysis for {total} articles using DeepSeek...")
        
        for idx, row in news_df.iterrows():
            logger.info(f"\nAnalyzing {idx + 1}/{total}: {row['title'][:60]}...")
            
            analysis = self.analyze_article(row['title'], row['description'])
            
            if analysis and analysis.get('is_market_relevant', False):
                # Merge original news data and analysis result
                result = {
                    **row.to_dict(),
                    **analysis
                }
                results.append(result)
                logger.info(f"  ✅ Relevant! Score: {analysis.get('relevance_score')}/10")
                logger.info(f"  Companies: {', '.join(analysis.get('affected_companies', [])[:3])}")
            else:
                logger.info(f"  ⏭️  Not market-relevant, skipping...")
            
            # Avoid API rate limits (DeepSeek recommends 0.5-1s interval)
            time.sleep(0.8)
            
            # Periodically save progress
            if save_progress and (idx + 1) % 10 == 0:
                self._save_progress(results, idx + 1)
        
        logger.info(f"\n✅ Analysis complete! {len(results)}/{total} market-relevant stories found.")
        logger.info(f"📊 Success rate: {len(results)/total*100:.1f}%")
        
        return results
    
    def _save_progress(self, results: list, count: int):
        """Save intermediate progress"""
        from pathlib import Path
        import pandas as pd
        from datetime import datetime
        
        progress_dir = Path('data/processed/progress')
        progress_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"analysis_progress_{count}_{timestamp}.json"
        filepath = progress_dir / filename
        
        pd.DataFrame(results).to_json(filepath, orient='records', indent=2, force_ascii=False)
        logger.info(f"  💾 Progress saved: {filepath}")


# ===== Quick test functions =====
def test_analyzer():
    """Test the AI analysis functionality"""
    analyzer = MarketImpactAnalyzer()
    
    # Test cases
    test_cases = [
        {
            "title": "Brazil faces worst rainfall in 50 years, coffee regions flooded",
            "description": "Heavy rains in Brazil's main coffee-growing regions have caused widespread flooding, affecting over 70% of coffee plantations. Industry experts warn this could lead to a 15-20% reduction in global coffee supply."
        },
        {
            "title": "Escalation in Middle East tensions; travel advisories issued",
            "description": "With escalating regional conflicts, multiple countries issued travel advisories recommending citizens avoid the area. Major airlines have adjusted routes."
        },
        {
            "title": "Local bakery wins award for best croissant in Paris",
            "description": "A small bakery in the 7th arrondissement has won the annual croissant competition, delighting locals with its traditional recipe."
        },
        {
            "title": "Typhoon Haikui approaching Taiwan; TSMC factories on alert",
            "description": "Super typhoon Haikui is forecasted to make landfall in Taiwan within 48 hours. TSMC's semiconductor facilities in Hsinchu have activated typhoon protocols; some production lines may be temporarily halted."
        }
    ]
    
    print("\n" + "="*80)
    print("🧪 Testing DeepSeek AI Analyzer")
    print("="*80 + "\n")
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{'='*80}")
        print(f"Test Case {i}:")
        print(f"Title: {case['title']}")
        print(f"{'='*80}\n")
        
        result = analyzer.analyze_article(case['title'], case['description'])
        
        if result:
            print(f"✅ Analysis successful!")
            print(f"\n📊 Results:")
            print(f"  Market Relevant: {result['is_market_relevant']}")
            print(f"  Relevance Score: {result.get('relevance_score')}/10")
            print(f"  Confidence: {result.get('confidence_level')}")
            
            if result['is_market_relevant']:
                print(f"\n🏢 Affected Companies:")
                for company in result.get('affected_companies', []):
                    print(f"    - {company}")
                
                print(f"\n🔗 Reasoning Chain:")
                print(f"    {result.get('reasoning_chain')}")
                
                print(f"\n💡 Layman Explanation:")
                print(f"    {result.get('layman_explanation')}")
        else:
            print(f"❌ Analysis failed")
        
        print("\n")
        time.sleep(1)  # Avoid API rate limits


def test_batch_analyze():
    """Test batch analysis (using real news)"""
    from src.news_fetcher import NewsFetcher
    import pandas as pd
    
    print("\n" + "="*80)
    print("🧪 Testing Batch Analysis with Real News")
    print("="*80 + "\n")
    
    # Fetch a small set of news for testing
    fetcher = NewsFetcher()
    news_df = fetcher.fetch_all_sources(hours_back=24)
    
    print(f"📰 Fetched {len(news_df)} articles")
    print(f"Testing with first 5 articles...\n")
    
    # Only test first 5
    test_df = news_df.head(5)
    
    # Analyze
    analyzer = MarketImpactAnalyzer()
    results = analyzer.batch_analyze(test_df, save_progress=False)
    
    # Show results
    print("\n" + "="*80)
    print(f"📊 Summary: {len(results)}/5 articles are market-relevant")
    print("="*80 + "\n")
    
    if results:
        results_df = pd.DataFrame(results)
        print(results_df[['title', 'relevance_score', 'affected_companies', 'impact_direction']])
    
    return results


if __name__ == '__main__':
    # Run tests
    print("\n🚀 Choose test mode:")
    print("1. Test individual articles (4 examples)")
    print("2. Test batch analysis (real news)")
    
    choice = input("\nEnter choice (1 or 2): ").strip()
    
    if choice == '1':
        test_analyzer()
    elif choice == '2':
        test_batch_analyze()
    else:
        print("Invalid choice. Running simple test...")
        test_analyzer()
