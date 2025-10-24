# scripts/master_pipeline.py
"""
Master Pipeline - One-click full automation
Integrates all modules: data generation → AI audio → sync → deploy → cleanup
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

import logging
from datetime import datetime
import argparse

from scripts.run_daily_pipeline import DailyPipeline
from src.audio_generator import PodcastGenerator
from scripts.sync_to_frontend import FrontendSync
from src.file_cleaner import FileCleaner

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/outputs/master_pipeline.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ===== Pre-configured paths =====
# Directory where this script is located
SCRIPT_DIR = Path(__file__).parent

# Backend root (Daily Finance) - two levels up
BACKEND_ROOT = SCRIPT_DIR.parent

# Frontend root (Daily Finance Podcast) - same level as backend
FRONTEND_ROOT = BACKEND_ROOT.parent / "Daily_Finance_Podcast"


class MasterPipeline:
    def __init__(self, test_mode: bool = False, skip_audio: bool = False):
        """
        Args:
            test_mode: Test mode (process only a small amount of data)
            skip_audio: Skip audio generation (for quick testing)
        """
        self.test_mode = test_mode
        self.skip_audio = skip_audio
        self.date = datetime.now().strftime('%Y-%m-%d')

        self.stats = {
            'start_time': datetime.now(),
            'steps_completed': [],
            'errors': []
        }

        logger.info("="*80)
        logger.info("🚀 MASTER PIPELINE - Full Automation")
        logger.info("="*80)
        logger.info(f"Date: {self.date}")
        logger.info(f"Mode: {'TEST' if test_mode else 'PRODUCTION'}")
        logger.info(f"Audio: {'SKIP' if skip_audio else 'GENERATE'}")
        logger.info("="*80 + "\n")

    def run(self):
        """Run the complete pipeline"""
        try:
            # Step 1-3: Data generation and analysis
            logger.info("\n" + "="*80)
            logger.info("PHASE 1: Data Generation & Analysis")
            logger.info("="*80 + "\n")

            pipeline = DailyPipeline(
                hours_back=24,
                top_n=7,
                test_mode=self.test_mode
            )

            success = pipeline.run()

            if not success:
                logger.error("❌ Data pipeline failed!")
                return False

            self.stats['steps_completed'].extend(pipeline.stats['steps_completed'])

            # Step 4: AI audio generation
            if not self.skip_audio:
                logger.info("\n" + "="*80)
                logger.info("PHASE 2: AI Podcast Generation")
                logger.info("="*80 + "\n")

                success = self.generate_podcast()

                if not success:
                    logger.warning("⚠️ Podcast generation failed, continuing...")
            else:
                logger.info("\n⏭️  Skipping audio generation (--skip-audio)\n")

            # Step 5: Sync to frontend
            logger.info("\n" + "="*80)
            logger.info("PHASE 3: Frontend Sync & Deployment")
            logger.info("="*80 + "\n")

            success = self.sync_to_frontend()

            if not success:
                logger.error("❌ Frontend sync failed!")
                return False

            # Step 6: Clean up old files
            logger.info("\n" + "="*80)
            logger.info("PHASE 4: Cleanup Old Files (7+ days)")
            logger.info("="*80 + "\n")

            self.cleanup_old_files()

            # Finish
            self.print_summary()

            return True

        except KeyboardInterrupt:
            logger.warning("\n⚠️ Pipeline interrupted by user")
            return False

        except Exception as e:
            logger.error(f"\n❌ Pipeline failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def generate_podcast(self) -> bool:
        """Generate podcast audio"""
        try:
            # Load ranked stories
            ranked_file = BACKEND_ROOT / 'data' / 'processed' / f'ranked_stories_{self.date.replace("-", "")}*.json'

            import glob
            files = glob.glob(str(ranked_file).replace('*', '*'))

            if not files:
                logger.error("❌ No ranked stories found")
                return False

            latest_file = max(files, key=lambda p: Path(p).stat().st_mtime)

            import pandas as pd
            ranked_df = pd.read_json(latest_file)

            # Generate podcast
            generator = PodcastGenerator()

            result = generator.generate_podcast(
                ranked_df,
                output_dir=BACKEND_ROOT / 'data' / 'outputs',
                date=self.date
            )

            self.stats['steps_completed'].append('podcast_generation')

            return True

        except Exception as e:
            logger.error(f"❌ Podcast generation error: {e}")
            self.stats['errors'].append(f"Podcast: {str(e)}")
            return False

    def sync_to_frontend(self) -> bool:
        """Sync to frontend and deploy"""
        try:
            syncer = FrontendSync()

            success = syncer.sync_all(
                date=self.date,
                podcast_path=None,  # auto-detect
                auto_deploy=True    # auto git push
            )

            if success:
                self.stats['steps_completed'].append('frontend_sync')

            return success

        except Exception as e:
            logger.error(f"❌ Sync error: {e}")
            self.stats['errors'].append(f"Sync: {str(e)}")
            return False

    def cleanup_old_files(self):
        """Clean up files older than 7 days"""
        try:
            cleaner = FileCleaner(BACKEND_ROOT, FRONTEND_ROOT, days_to_keep=7)

            stats = cleaner.clean_all()

            self.stats['steps_completed'].append('file_cleanup')
            self.stats['cleanup_stats'] = stats

        except Exception as e:
            logger.error(f"❌ Cleanup error: {e}")
            self.stats['errors'].append(f"Cleanup: {str(e)}")

    def print_summary(self):
        """Print execution summary"""
        end_time = datetime.now()
        duration = (end_time - self.stats['start_time']).total_seconds()

        logger.info("\n" + "="*80)
        logger.info("📊 MASTER PIPELINE SUMMARY")
        logger.info("="*80)

        logger.info(f"\n⏱️  Total Duration: {int(duration//60)}m {int(duration%60)}s")
        logger.info(f"📅 Date: {self.date}")

        logger.info(f"\n✅ Steps Completed: {len(self.stats['steps_completed'])}")
        for step in self.stats['steps_completed']:
            logger.info(f"   ✓ {step}")

        if self.stats.get('errors'):
            logger.info(f"\n❌ Errors: {len(self.stats['errors'])}")
            for error in self.stats['errors']:
                logger.info(f"   ✗ {error}")

        logger.info("\n" + "="*80)
        logger.info("🎉 PIPELINE COMPLETE!")
        logger.info("="*80)
        logger.info(f"""
Next steps:
1. ✅ Website will update in ~30 seconds
2. 🌐 Visit: https://your-lovable-site.com 
3. 📧 (Optional) Send email notification to subscribers
        """)
        logger.info("="*80 + "\n")


def main():
    """Command-line entry point"""
    parser = argparse.ArgumentParser(
        description='Master Pipeline - Complete Automation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Standard run (full pipeline)
  python scripts/master_pipeline.py

  # Test mode (quick validation)
  python scripts/master_pipeline.py --test

  # Skip audio generation (quick test)
  python scripts/master_pipeline.py --skip-audio

  # Combined
  python scripts/master_pipeline.py --test --skip-audio
        """
    )

    parser.add_argument(
        '--test',
        action='store_true',
        help='Run in test mode (process only 10 articles)'
    )

    parser.add_argument(
        '--skip-audio',
        action='store_true',
        help='Skip audio generation (for quick testing)'
    )

    args = parser.parse_args()

    # Run Master Pipeline
    master = MasterPipeline(
        test_mode=args.test,
        skip_audio=args.skip_audio
    )

    success = master.run()

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()