# src/story_ranker.py
"""
Step 3: Intelligent Story Ranking and Filtering
Function: Score AI-analyzed news on multiple dimensions and select the most valuable stories
"""

import pandas as pd
import numpy as np
from typing import List, Dict
import logging
from datetime import datetime
from pathlib import Path
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StoryRanker:
    def __init__(self, top_n: int = 7):
        """
        Initialize the story ranker

        Args:
            top_n: Select the top N stories
        """
        self.top_n = top_n

        # Scoring weight configuration
        self.weights = {
            'relevance': 0.35,      # AI-given relevance score
            'novelty': 0.30,        # Non-obvious connections (novelty)
            'impact': 0.25,         # Impact scope (number of companies, industries)
            'timeliness': 0.10      # Timeliness
        }
        
        logger.info(f"✅ StoryRanker initialized (top_n={top_n})")
    
    def calculate_novelty_score(self, row: pd.Series) -> float:
        """
        Calculate novelty score (non-obvious connections)

        Scoring logic:
        - News category is not finance/business → High score
        - Reasoning chain is long (more steps) → High score
        - Contains specific keywords (weather, politics, culture, etc.) → Bonus points
        """
        score = 5.0  # Base score

        # 1. Non-financial category bonus
        non_finance_categories = [
            'world', 'asia', 'latin_america', 'europe', 
            'environment', 'science', 'health'
        ]
        if row.get('category', '').lower() in non_finance_categories:
            score += 3.0

        # 2. Indirect connection keyword bonus
        indirect_keywords = [
            'weather', 'climate', 'rain', 'drought', 'flood', 'hurricane', 'typhoon',
            'election', 'political', 'war', 'conflict', 'crisis',
            'strike', 'protest', 'regulation', 'ban',
            'technology', 'breakthrough', 'innovation',
            'health', 'disease', 'pandemic'
        ]
        
        title_lower = str(row.get('title', '')).lower()
        desc_lower = str(row.get('description', '')).lower()
        text = title_lower + ' ' + desc_lower
        
        keyword_matches = sum(1 for keyword in indirect_keywords if keyword in text)
        score += min(keyword_matches * 0.5, 2.0)  # Max 2 points

        # 3. Reasoning chain length bonus (more steps = more interesting)
        reasoning_chain = str(row.get('reasoning_chain', ''))
        arrow_count = reasoning_chain.count('→')
        if arrow_count >= 5:
            score += 2.0
        elif arrow_count >= 3:
            score += 1.0

        # Normalize to 0-10
        return min(score, 10.0)
    
    def calculate_impact_score(self, row: pd.Series) -> float:
        """
        Calculate impact scope score

        Scoring logic:
        - More affected companies → Higher score
        - More affected industries → Higher score
        - Well-known large companies → Bonus points
        """
        score = 5.0  # Base score

        # 1. Company count
        companies = row.get('affected_companies', [])
        if isinstance(companies, list):
            company_count = len(companies)
            score += min(company_count * 0.5, 3.0)  # Max 3 points

        # 2. Industry count
        sectors = row.get('affected_sectors', [])
        if isinstance(sectors, list):
            sector_count = len(sectors)
            score += min(sector_count * 0.3, 2.0)  # Max 2 points
        
        # 3. Well-known company bonus
        famous_companies = [
            'Apple', 'Microsoft', 'Amazon', 'Google', 'Meta', 'Tesla', 
            'Nvidia', 'Starbucks', 'Nike', 'Coca-Cola', 'McDonald',
            'ExxonMobil', 'Shell', 'BP', 'Nestle', 'Unilever',
            'JPMorgan', 'Bank of America', 'Goldman Sachs'
        ]
        
        if isinstance(companies, list):
            famous_count = sum(1 for company in companies 
                             if any(famous in company for famous in famous_companies))
            score += min(famous_count * 0.5, 2.0)  # Max 2 points

        # Normalize to 0-10
        return min(score, 10.0)
    
    def calculate_timeliness_score(self, row: pd.Series) -> float:
        """
        Calculate timeliness score

        Scoring logic:
        - More recent news → Higher score
        """
        try:
            pub_date = pd.to_datetime(row.get('published'))
            now = pd.Timestamp.now()
            hours_ago = (now - pub_date).total_seconds() / 3600

            # 6 Hours: 10 points
            # 12 Hours: 8 points
            # 24 Hours: 6 points
            # Over 24 Hours: 5 points
            if hours_ago <= 6:
                return 10.0
            elif hours_ago <= 12:
                return 8.0
            elif hours_ago <= 24:
                return 6.0
            else:
                return 5.0
                
        except:
            return 5.0  # Default score
    
    def calculate_total_score(self, row: pd.Series) -> Dict[str, float]:
        """
        Calculate total score

        Returns:
            A dictionary containing individual scores and total score
        """
        # Individual scores
        relevance_score = float(row.get('relevance_score', 5.0))
        novelty_score = self.calculate_novelty_score(row)
        impact_score = self.calculate_impact_score(row)
        timeliness_score = self.calculate_timeliness_score(row)

        # Weigh total score
        total_score = (
            relevance_score * self.weights['relevance'] +
            novelty_score * self.weights['novelty'] +
            impact_score * self.weights['impact'] +
            timeliness_score * self.weights['timeliness']
        )
        
        return {
            'relevance_score': relevance_score,
            'novelty_score': novelty_score,
            'impact_score': impact_score,
            'timeliness_score': timeliness_score,
            'total_score': round(total_score, 2)
        }
    
    def deduplicate_stories(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Deduplicate: Merge similar stories

        Deduplication strategy:
        - Keep only one story with high title similarity
        - Merge stories involving the same company
        """
        if df.empty:
            return df
        
        logger.info(f"🔍 Deduplicating {len(df)} stories...")

        # Simple deduplication: Based on the first 50 characters of the title
        df['title_key'] = df['title'].str[:50].str.lower()
        df_dedup = df.drop_duplicates(subset=['title_key'], keep='first')
        df_dedup = df_dedup.drop(columns=['title_key'])
        
        removed = len(df) - len(df_dedup)
        if removed > 0:
            logger.info(f"  ✅ Removed {removed} duplicate stories")
        
        return df_dedup
    
    def rank_stories(self, analyzed_df: pd.DataFrame) -> pd.DataFrame:
        """
        Rank and filter stories
        
        Args:
            analyzed_df: AI-analyzed DataFrame

        Returns:
            Ranked Top N stories
        """
        if analyzed_df.empty:
            logger.warning("⚠️ No stories to rank!")
            return pd.DataFrame()
        
        logger.info(f"\n⭐ Ranking {len(analyzed_df)} stories...")
        
        # 1. Deduplicate
        df = self.deduplicate_stories(analyzed_df.copy())
        
        # 2. Calculate individual scores
        scores_list = []
        for idx, row in df.iterrows():
            scores = self.calculate_total_score(row)
            scores_list.append(scores)
        
        # 3. Add scores to DataFrame
        scores_df = pd.DataFrame(scores_list)
        df = pd.concat([df.reset_index(drop=True), scores_df], axis=1)
        
        ## Remove duplicate columns (keep the new scoring columns)
        df = df.loc[:, ~df.columns.duplicated(keep='last')]

        # 4. Sort by total score
        df = df.sort_values('total_score', ascending=False)

        # 5. Add rank
        df['rank'] = range(1, len(df) + 1)

        # 6. Select Top N
        top_stories = df.head(self.top_n)

        # 7. Show statistics
        logger.info(f"\n📊 Scoring Statistics:")
        logger.info(f"  Average scores:")
        logger.info(f"    Relevance:   {df['relevance_score'].mean():.2f}/10")
        logger.info(f"    Novelty:     {df['novelty_score'].mean():.2f}/10")
        logger.info(f"    Impact:      {df['impact_score'].mean():.2f}/10")
        logger.info(f"    Timeliness:  {df['timeliness_score'].mean():.2f}/10")
        logger.info(f"    Total:       {df['total_score'].mean():.2f}/10")
        
        logger.info(f"\n🏆 Top {len(top_stories)} Stories Selected:")
        for idx, row in top_stories.iterrows():
            logger.info(f"  #{row['rank']}: {row['title'][:60]}...")
            logger.info(f"      Score: {row['total_score']:.2f} "
                       f"(R:{row['relevance_score']:.1f} "
                       f"N:{row['novelty_score']:.1f} "
                       f"I:{row['impact_score']:.1f} "
                       f"T:{row['timeliness_score']:.1f})")
        
        return top_stories
    
    def save_ranked_stories(self, ranked_df: pd.DataFrame, 
                           output_dir: str = 'data/processed') -> Path:
        """
        Save ranked stories
        
        Returns:
            Path to the saved file
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"ranked_stories_{timestamp}.json"
        filepath = Path(output_dir) / filename

        # Save as JSON
        ranked_df.to_json(filepath, orient='records', indent=2, force_ascii=False)
        
        logger.info(f"\n💾 Ranked stories saved to: {filepath}")
        
        return filepath
    
    def get_summary_stats(self, ranked_df: pd.DataFrame) -> Dict:
        """
        Generate summary statistics
        
        Returns:
            Statistics dictionary
        """
        if ranked_df.empty:
            return {}
        
        stats = {
            'total_stories': len(ranked_df),
            'date': datetime.now().strftime('%Y-%m-%d'),
            'average_scores': {
                'relevance': float(ranked_df['relevance_score'].mean()),
                'novelty': float(ranked_df['novelty_score'].mean()),
                'impact': float(ranked_df['impact_score'].mean()),
                'timeliness': float(ranked_df['timeliness_score'].mean()),
                'total': float(ranked_df['total_score'].mean())
            },
            'top_story': {
                'title': ranked_df.iloc[0]['title'],
                'score': float(ranked_df.iloc[0]['total_score']),
                'companies': ranked_df.iloc[0].get('affected_companies', [])
            },
            'categories_distribution': ranked_df['category'].value_counts().to_dict(),
            'total_companies': len(set(
                company 
                for companies in ranked_df['affected_companies'] 
                if isinstance(companies, list)
                for company in companies
            ))
        }
        
        return stats


# ===== Test Function =====
def test_story_ranker():
    """
    Test story ranking functionality
    """
    print("\n" + "="*80)
    print("🧪 Testing StoryRanker")
    print("="*80 + "\n")

    # Create test data
    test_data = [
        {
            'title': 'Brazil faces worst rainfall in 50 years, coffee regions flooded',
            'source': 'BBC World',
            'category': 'world',
            'description': 'Heavy rains in Brazil...',
            'link': 'https://example.com/1',
            'published': '2025-10-23T05:00:00',
            'is_market_relevant': True,
            'relevance_score': 9.0,
            'reasoning_chain': 'Rain → Coffee shortage → Price increase → Starbucks cost → Stock impact',
            'affected_companies': ['Starbucks', 'Nestle', 'JDE Peet\'s'],
            'affected_sectors': ['Consumer Staples', 'Commodities'],
            'impact_direction': 'negative',
            'layman_explanation': 'Your latte is getting more expensive!'
        },
        {
            'title': 'Middle East tensions escalate, oil supply concerns rise',
            'source': 'Reuters',
            'category': 'world',
            'description': 'Regional conflicts...',
            'link': 'https://example.com/2',
            'published': '2025-10-23T08:00:00',
            'is_market_relevant': True,
            'relevance_score': 8.5,
            'reasoning_chain': 'Conflict → Oil supply risk → Energy prices',
            'affected_companies': ['ExxonMobil', 'Shell', 'BP'],
            'affected_sectors': ['Energy', 'Transportation'],
            'impact_direction': 'negative',
            'layman_explanation': 'Gas prices might go up at the pump.'
        },
        {
            'title': 'Tech startup raises $10M in series A funding',
            'source': 'TechCrunch',
            'category': 'business',
            'description': 'A small tech startup...',
            'link': 'https://example.com/3',
            'published': '2025-10-22T20:00:00',
            'is_market_relevant': True,
            'relevance_score': 4.0,
            'reasoning_chain': 'Funding → Company growth',
            'affected_companies': ['Unknown Startup'],
            'affected_sectors': ['Technology'],
            'impact_direction': 'positive',
            'layman_explanation': 'A small company got some money.'
        },
        {
            'title': 'Typhoon approaches Taiwan, TSMC factories on alert',
            'source': 'BBC Asia',
            'category': 'asia',
            'description': 'Super typhoon heading to Taiwan...',
            'link': 'https://example.com/4',
            'published': '2025-10-23T09:00:00',
            'is_market_relevant': True,
            'relevance_score': 9.5,
            'reasoning_chain': 'Typhoon → TSMC shutdown → Chip shortage → Apple/Nvidia supply → Stock prices',
            'affected_companies': ['TSMC', 'Apple', 'Nvidia', 'AMD'],
            'affected_sectors': ['Technology', 'Semiconductors', 'Electronics'],
            'impact_direction': 'negative',
            'layman_explanation': 'Your next iPhone might be delayed because of bad weather in Taiwan.'
        }
    ]

    # Create DataFrame
    test_df = pd.DataFrame(test_data)
    
    print(f"📊 Test data: {len(test_df)} stories\n")

    # Initialize ranker
    ranker = StoryRanker(top_n=3)

    # Execute ranking
    ranked_stories = ranker.rank_stories(test_df)

    # Show detailed results
    print("\n" + "="*80)
    print("📋 Detailed Results:")
    print("="*80 + "\n")
    
    for idx, row in ranked_stories.iterrows():
        print(f"Rank #{row['rank']}: {row['title']}")
        print(f"  Total Score: {row['total_score']:.2f}/10")
        print(f"  Breakdown:")
        print(f"    - Relevance (AI):  {row['relevance_score']:.1f}/10 (weight: 35%)")
        print(f"    - Novelty:         {row['novelty_score']:.1f}/10 (weight: 30%)")
        print(f"    - Impact:          {row['impact_score']:.1f}/10 (weight: 25%)")
        print(f"    - Timeliness:      {row['timeliness_score']:.1f}/10 (weight: 10%)")
        print(f"  Companies: {', '.join(row['affected_companies'][:3])}")
        print(f"  Explanation: {row['layman_explanation']}")
        print()

    # Get summary statistics
    stats = ranker.get_summary_stats(ranked_stories)
    
    print("="*80)
    print("📈 Summary Statistics:")
    print("="*80)
    print(json.dumps(stats, indent=2, ensure_ascii=False))

    # Save results
    filepath = ranker.save_ranked_stories(ranked_stories)
    print(f"\n✅ Test complete! Results saved to: {filepath}")
    
    return ranked_stories


def test_with_real_data():
    """
    Test with real analysis data
    """
    print("\n" + "="*80)
    print("🧪 Testing with Real Analysis Data")
    print("="*80 + "\n")

    # Find the latest processed file
    processed_dir = Path('data/processed')
    
    if not processed_dir.exists():
        print("❌ No processed data found. Please run ai_analyzer.py first.")
        return

    # Find the latest analyzed file
    analyzed_files = list(processed_dir.glob('analyzed_*.json'))
    
    if not analyzed_files:
        print("❌ No analyzed_*.json files found in data/processed/")
        print("💡 Run this command first: python src/ai_analyzer.py")
        return
    
    latest_file = max(analyzed_files, key=lambda p: p.stat().st_mtime)
    print(f"📂 Loading: {latest_file}\n")

    # Load data
    analyzed_df = pd.read_json(latest_file)
    print(f"📊 Loaded {len(analyzed_df)} analyzed stories\n")

    # Initialize ranker
    ranker = StoryRanker(top_n=7)
    ranked_stories = ranker.rank_stories(analyzed_df)

    # Save results
    filepath = ranker.save_ranked_stories(ranked_stories)

    # Get summary statistics
    stats = ranker.get_summary_stats(ranked_stories)
    
    print("\n" + "="*80)
    print("📈 Summary Statistics:")
    print("="*80)
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    
    print(f"\n✅ Test complete!")
    
    return ranked_stories


if __name__ == '__main__':
    print("\n🚀 Choose test mode:")
    print("1. Test with sample data (4 examples)")
    print("2. Test with real analysis data")
    
    choice = input("\nEnter choice (1 or 2): ").strip()
    
    if choice == '1':
        test_story_ranker()
    elif choice == '2':
        test_with_real_data()
    else:
        print("Invalid choice. Running sample test...")
        test_story_ranker()