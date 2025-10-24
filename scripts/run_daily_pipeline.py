# scripts/run_daily_pipeline.py
"""
Daily Automation Pipeline - Run the full workflow with one click
Integrates all modules from news fetching to report generation

Usage:
    python scripts/run_daily_pipeline.py
    python scripts/run_daily_pipeline.py --hours 48  # Fetch news from the past 48 hours
    python scripts/run_daily_pipeline.py --top-n 5   # Select top 5 stories
    python scripts/run_daily_pipeline.py --test      # Test mode (process only 10 articles)
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

import argparse
import logging
from datetime import datetime
from typing import Dict, Optional
import json
import traceback

from src.news_fetcher import NewsFetcher
from src.ai_analyzer import MarketImpactAnalyzer
from src.story_ranker import StoryRanker
from src.report_generator import ReportGenerator

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/outputs/pipeline.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class DailyPipeline:
    def __init__(self, hours_back: int = 24, top_n: int = 7, test_mode: bool = False):
        """
        Initialize the daily pipeline
        
        Args:
            hours_back: How many hours back to fetch news
            top_n: Number of top stories to select
            test_mode: Test mode (process only a small amount of data)
        """
        self.hours_back = hours_back
        self.top_n = top_n
        self.test_mode = test_mode
        
        self.start_time = datetime.now()
        self.date = self.start_time.strftime('%Y-%m-%d')
        
        # Initialize modules
        self.fetcher = NewsFetcher()
        self.analyzer = MarketImpactAnalyzer()
        self.ranker = StoryRanker(top_n=top_n)
        self.generator = ReportGenerator()
        
        # Statistics
        self.stats = {
            'start_time': self.start_time.isoformat(),
            'date': self.date,
            'steps_completed': [],
            'errors': []
        }
        
        logger.info("="*80)
        logger.info("🚀 Daily Finance Podcast Pipeline Started")
        logger.info("="*80)
        logger.info(f"Date: {self.date}")
        logger.info(f"Mode: {'TEST' if test_mode else 'PRODUCTION'}")
        logger.info(f"Hours back: {hours_back}")
        logger.info(f"Top N stories: {top_n}")
        logger.info("="*80 + "\n")
    
    def step1_fetch_news(self) -> Optional[object]:
        """
        Step 1: Fetch news
        
        Returns:
            News DataFrame, returns None on failure
        """
        try:
            logger.info("\n" + "="*80)
            logger.info("📰 STEP 1: Fetching News")
            logger.info("="*80)
            
            news_df = self.fetcher.fetch_all_sources(hours_back=self.hours_back)
            
            if news_df.empty:
                logger.error("❌ No news fetched!")
                self.stats['errors'].append("Step 1: No news fetched")
                return None
            
            # Test mode: limit to 10 articles
            if self.test_mode:
                logger.info("🧪 TEST MODE: Limiting to 10 articles")
                news_df = news_df.head(10)
            
            # Save raw data
            filepath = self.fetcher.save_raw_data(news_df)
            
            self.stats['step1_news_count'] = len(news_df)
            self.stats['step1_file'] = str(filepath)
            self.stats['steps_completed'].append('step1_fetch_news')
            
            logger.info(f"\n✅ Step 1 Complete: {len(news_df)} articles fetched")
            
            return news_df
            
        except Exception as e:
            logger.error(f"❌ Step 1 Failed: {e}")
            logger.error(traceback.format_exc())
            self.stats['errors'].append(f"Step 1: {str(e)}")
            return None
    
    def step2_analyze_news(self, news_df) -> Optional[list]:
        """
        Step 2: AI market impact analysis
        
        Args:
            news_df: News DataFrame
            
        Returns:
            List of analysis results, returns None on failure
        """
        try:
            logger.info("\n" + "="*80)
            logger.info("🤖 STEP 2: AI Market Impact Analysis")
            logger.info("="*80)
            
            # Batch analysis
            max_articles = 10 if self.test_mode else None
            analyzed_results = self.analyzer.batch_analyze(
                news_df, 
                save_progress=True,
                max_articles=max_articles
            )
            
            if not analyzed_results:
                logger.warning("⚠️ No market-relevant stories found!")
                self.stats['errors'].append("Step 2: No relevant stories")
                return None
            
            self.stats['step2_analyzed_count'] = len(news_df)
            self.stats['step2_relevant_count'] = len(analyzed_results)
            self.stats['step2_relevance_rate'] = f"{len(analyzed_results)/len(news_df)*100:.1f}%"
            self.stats['steps_completed'].append('step2_analyze_news')
            
            logger.info(f"\n✅ Step 2 Complete: {len(analyzed_results)}/{len(news_df)} stories are market-relevant")
            
            return analyzed_results
            
        except Exception as e:
            logger.error(f"❌ Step 2 Failed: {e}")
            logger.error(traceback.format_exc())
            self.stats['errors'].append(f"Step 2: {str(e)}")
            return None
    
    def step3_rank_stories(self, analyzed_results: list) -> Optional[object]:
        """
        Step 3: Rank and filter stories
        
        Args:
            analyzed_results: List of analysis results
            
        Returns:
            Ranked DataFrame, returns None on failure
        """
        try:
            logger.info("\n" + "="*80)
            logger.info("⭐ STEP 3: Ranking Stories")
            logger.info("="*80)
            
            import pandas as pd
            analyzed_df = pd.DataFrame(analyzed_results)
            
            # Ranking
            ranked_df = self.ranker.rank_stories(analyzed_df)
            
            if ranked_df.empty:
                logger.error("❌ No stories after ranking!")
                self.stats['errors'].append("Step 3: No ranked stories")
                return None
            
            # Save ranking results
            filepath = self.ranker.save_ranked_stories(ranked_df)
            
            # Get summary stats
            ranking_stats = self.ranker.get_summary_stats(ranked_df)
            
            self.stats['step3_ranked_count'] = len(ranked_df)
            self.stats['step3_file'] = str(filepath)
            self.stats['step3_stats'] = ranking_stats
            self.stats['steps_completed'].append('step3_rank_stories')
            
            logger.info(f"\n✅ Step 3 Complete: Top {len(ranked_df)} stories selected")
            
            return ranked_df
            
        except Exception as e:
            logger.error(f"❌ Step 3 Failed: {e}")
            logger.error(traceback.format_exc())
            self.stats['errors'].append(f"Step 3: {str(e)}")
            return None
    
    def step4_generate_reports(self, ranked_df) -> Optional[Dict]:
        """
        Step 4: Generate reports in various formats
        
        Args:
            ranked_df: Ranked DataFrame
            
        Returns:
            Dictionary of file paths, returns None on failure
        """
        try:
            logger.info("\n" + "="*80)
            logger.info("📝 STEP 4: Generating Reports")
            logger.info("="*80)
            
            # Generate all reports
            results = self.generator.generate_all(
                ranked_df, 
                podcast_filename=f"podcast_{self.date}.mp3",
                date=self.date
            )
            
            self.stats['step4_files'] = {
                k: str(v) for k, v in results.items()
            }
            self.stats['steps_completed'].append('step4_generate_reports')
            
            logger.info(f"\n✅ Step 4 Complete: All reports generated")
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Step 4 Failed: {e}")
            logger.error(traceback.format_exc())
            self.stats['errors'].append(f"Step 4: {str(e)}")
            return None
    
    def print_summary(self, report_files: Optional[Dict] = None):
        """
        Print execution summary
        """
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        self.stats['end_time'] = end_time.isoformat()
        self.stats['duration_seconds'] = duration
        self.stats['duration_formatted'] = f"{int(duration//60)}m {int(duration%60)}s"
        
        logger.info("\n" + "="*80)
        logger.info("📊 PIPELINE EXECUTION SUMMARY")
        logger.info("="*80)
        
        logger.info(f"\n⏱️  Duration: {self.stats['duration_formatted']}")
        logger.info(f"📅 Date: {self.date}")
        logger.info(f"{'🧪 Mode: TEST' if self.test_mode else '🚀 Mode: PRODUCTION'}")
        
        logger.info(f"\n✅ Steps Completed: {len(self.stats['steps_completed'])}/4")
        for step in self.stats['steps_completed']:
            logger.info(f"   ✓ {step}")
        
        if self.stats.get('errors'):
            logger.info(f"\n❌ Errors: {len(self.stats['errors'])}")
            for error in self.stats['errors']:
                logger.info(f"   ✗ {error}")
        
        logger.info(f"\n📈 Statistics:")
        logger.info(f"   News Fetched:      {self.stats.get('step1_news_count', 0)}")
        logger.info(f"   Market Relevant:   {self.stats.get('step2_relevant_count', 0)}")
        logger.info(f"   Relevance Rate:    {self.stats.get('step2_relevance_rate', 'N/A')}")
        logger.info(f"   Stories Selected:  {self.stats.get('step3_ranked_count', 0)}")
        
        if report_files:
            logger.info(f"\n📄 Generated Files:")
            for report_type, filepath in report_files.items():
                logger.info(f"   ✓ {report_type}: {filepath}")
        
        # Next steps guide
        if len(self.stats['steps_completed']) == 4 and report_files:
            logger.info(f"\n" + "="*80)
            logger.info("📋 NEXT STEPS")
            logger.info("="*80)
            logger.info(f"""
1. 🎙️ Generate Podcast in NotebookLM:
   - Open: https://notebooklm.google.com 
   - Upload: {report_files.get('markdown', 'N/A')}
   - Add sources from URLs: {report_files.get('source_urls_txt', 'N/A')}
     * Open the TXT file
     * Copy all URLs
     * In NotebookLM click "Add source" → "From URL"
     * Paste all URLs (NotebookLM will auto-detect multiple lines)
   - Click: "Generate Audio Overview"
   - Wait: 5-10 minutes
   - Download: podcast_{self.date}.mp3

2. 🌐 Deploy to Website:
   - Upload: {report_files.get('website_json', 'N/A')}
   - Upload podcast MP3 to: /public/podcasts/
   - Website will auto-refresh

3. 📧 Send Email Notification (Optional):
   - Use: {report_files.get('email_html', 'N/A')}
   - Send via: SendGrid/Mailgun/Mailchimp
            """)
        
        # Save execution stats
        stats_file = Path('data/outputs') / f'pipeline_stats_{self.date}.json'
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(self.stats, f, indent=2, ensure_ascii=False)
        
        logger.info(f"\n💾 Execution stats saved: {stats_file}")
        
        logger.info("\n" + "="*80)
        if not self.stats.get('errors'):
            logger.info("✅ PIPELINE COMPLETED SUCCESSFULLY!")
        else:
            logger.info("⚠️ PIPELINE COMPLETED WITH ERRORS")
        logger.info("="*80 + "\n")
    
    def run(self):
        """
        Run the full pipeline
        """
        try:
            # Step 1: Fetch news
            news_df = self.step1_fetch_news()
            if news_df is None:
                self.print_summary()
                return False
            
            # Step 2: AI analysis
            analyzed_results = self.step2_analyze_news(news_df)
            if analyzed_results is None:
                self.print_summary()
                return False
            
            # Step 3: Ranking
            ranked_df = self.step3_rank_stories(analyzed_results)
            if ranked_df is None:
                self.print_summary()
                return False
            
            # Step 4: Generate reports
            report_files = self.step4_generate_reports(ranked_df)
            if report_files is None:
                self.print_summary()
                return False
            
            # Print summary
            self.print_summary(report_files)
            
            return True
            
        except KeyboardInterrupt:
            logger.warning("\n⚠️ Pipeline interrupted by user")
            self.stats['errors'].append("Pipeline interrupted by user")
            self.print_summary()
            return False
            
        except Exception as e:
            logger.error(f"\n❌ Pipeline failed with unexpected error: {e}")
            logger.error(traceback.format_exc())
            self.stats['errors'].append(f"Unexpected error: {str(e)}")
            self.print_summary()
            return False


def main():
    """
    Command-line entry point
    """
    parser = argparse.ArgumentParser(
        description='Daily Finance Podcast - Automated Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/run_daily_pipeline.py
  python scripts/run_daily_pipeline.py --hours 48 --top-n 5
  python scripts/run_daily_pipeline.py --test
        """
    )
    
    parser.add_argument(
        '--hours',
        type=int,
        default=24,
        help='Number of hours back to fetch news (default: 24)'
    )
    
    parser.add_argument(
        '--top-n',
        type=int,
        default=7,
        help='Number of top stories to select (default: 7)'
    )
    
    parser.add_argument(
        '--test',
        action='store_true',
        help='Run in test mode (process only 10 articles)'
    )
    
    args = parser.parse_args()
    
    # Run pipeline
    pipeline = DailyPipeline(
        hours_back=args.hours,
        top_n=args.top_n,
        test_mode=args.test
    )
    
    success = pipeline.run()
    
    # Exit code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()