# Daily Finance/scripts/sync_to_frontend.py
"""
Auto-sync backend-generated files to the Lovable frontend project
Paths are pre-configured, no need to enter them every time
"""

import shutil
import os
from pathlib import Path
from datetime import datetime
import sys
import logging
import json
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ===== Pre-configured paths (adjust to your environment) =====
# Directory where this script is located
SCRIPT_DIR = Path(__file__).parent

# Backend root (Daily Finance) - two levels up
BACKEND_ROOT = SCRIPT_DIR.parent

# Frontend root (Daily Finance Podcast) - same level as backend
FRONTEND_ROOT = BACKEND_ROOT.parent / "Daily_Finance_Podcast"


class FrontendSync:
    def __init__(self):
        """
        Initialize with pre-configured paths
        """
        self.backend_root = BACKEND_ROOT
        self.frontend_root = FRONTEND_ROOT

        # Backend output folder
        self.backend_outputs = self.backend_root / 'data' / 'outputs'

        # Frontend target folders
        self.frontend_data = self.frontend_root / 'public' / 'data'
        self.frontend_podcasts = self.frontend_root / 'public' / 'podcasts'
        self.frontend_email = self.frontend_root / 'public' / 'email'

        # Validate paths
        if not self.backend_root.exists():
            raise FileNotFoundError(f"❌ Backend project path does not exist: {self.backend_root}")

        if not self.frontend_root.exists():
            raise FileNotFoundError(f"❌ Frontend project path does not exist: {self.frontend_root}")

        # Ensure frontend folders exist
        self.frontend_data.mkdir(parents=True, exist_ok=True)
        self.frontend_podcasts.mkdir(parents=True, exist_ok=True)
        self.frontend_email.mkdir(parents=True, exist_ok=True)

        logger.info("="*80)
        logger.info("🔄 Frontend Sync Initialized")
        logger.info("="*80)
        logger.info(f"Backend:  {self.backend_outputs}")
        logger.info(f"Frontend: {self.frontend_root}")
        logger.info("="*80 + "\n")

    def sync_daily_data(self, date: Optional[str] = None) -> bool:
        """
        Sync daily JSON data

        Args:
            date: Date (YYYY-MM-DD), defaults to today

        Returns:
            Success flag
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        logger.info(f"📊 Syncing daily data for {date}...")

        # Source: data/outputs/daily_data_YYYY-MM-DD.json
        source_file = self.backend_outputs / f"daily_data_{date}.json"

        if not source_file.exists():
            logger.error(f"   ❌ Source file not found: {source_file.name}")
            logger.info(f"   💡 Run pipeline first:")
            logger.info(f"      python scripts/run_daily_pipeline.py")
            return False

        # Destination: keep original filename (with date)
        target_file = self.frontend_data / f"daily_data_{date}.json"

        # Copy file
        shutil.copy2(source_file, target_file)

        # Show file info
        size_kb = target_file.stat().st_size / 1024

        # Read and display summary
        with open(target_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            story_count = data.get('total_stories', 0)

        logger.info(f"   ✅ JSON copied: {target_file.name}")
        logger.info(f"   📄 File size: {size_kb:.1f} KB")
        logger.info(f"   📰 Stories: {story_count}\n")

        return True

    def sync_email_content(self, date: Optional[str] = None) -> bool:
        """
        Sync email content JSON
        
        Args:
            date: Date (YYYY-MM-DD)
            
        Returns:
            Success flag
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
            
        logger.info(f"📧 Syncing email content for {date}...")
        
        # Source: data/outputs/email_YYYY-MM-DD.json
        source_file = self.backend_outputs / f"email_{date}.json"
        
        if not source_file.exists():
            logger.warning(f"   ⚠️ Email JSON not found: {source_file.name}")
            return False
            
        # Destination: public/email/email_YYYY-MM-DD.json
        target_file = self.frontend_email / f"email_{date}.json"
        
        # Copy file
        shutil.copy2(source_file, target_file)
        
        logger.info(f"   ✅ Email JSON copied: {target_file.name}")
        return True

    def sync_podcast(self, date: Optional[str] = None, podcast_path: Optional[Path] = None) -> bool:
        """
        Sync podcast audio file

        Args:
            date: Date (YYYY-MM-DD)
            podcast_path: Audio file path if known

        Returns:
            Success flag
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        logger.info(f"🎙️ Syncing podcast for {date}...")

        # If no path provided, try common locations
        if podcast_path is None:
            local_downloads = Path.home() / 'Downloads'
            
            possible_locations = [
                # NotebookLM default download names
                local_downloads / 'Audio Overview.m4a',
                local_downloads / f'podcast_{date}.m4a',
                local_downloads / f'podcast_{date}.mp3',
                # Backend output folder
                self.backend_outputs / f'podcast_{date}.m4a',
                self.backend_outputs / f'podcast_{date}.mp3',
            ]

            podcast_path = None
            for location in possible_locations:
                if location.exists():
                    podcast_path = location
                    logger.info(f"   📁 Found: {location.name}")
                    break

        if podcast_path is None:
            # Try to resolve path if it's a string or Path object that hasn't been checked yet
            pass
            
        if podcast_path and not isinstance(podcast_path, Path):
             podcast_path = Path(podcast_path)

        if podcast_path is None or not podcast_path.exists():
            logger.warning(f"   ⚠️ Podcast file not found in common locations")
            logger.info(f"")
            logger.info(f"   📝 Please either:")
            logger.info(f"   1. Copy podcast to: {self.frontend_podcasts}/podcast_{date}.mp3")
            logger.info(f"   2. Or run with --podcast option:")
            logger.info(f"      python scripts/sync_to_frontend.py --podcast \"path/to/file.m4a\"")
            logger.info(f"")
            return False

        podcast_path = Path(podcast_path)

        # Destination: podcast_YYYY-MM-DD.{ext}
        extension = podcast_path.suffix  # .mp3 or .m4a
        target_file = self.frontend_podcasts / f"podcast_{date}{extension}"

        # Copy file
        shutil.copy2(podcast_path, target_file)

        # Show file info
        size_mb = target_file.stat().st_size / (1024 * 1024)

        logger.info(f"   ✅ Podcast copied: {target_file.name}")
        logger.info(f"   📄 File size: {size_mb:.1f} MB\n")

        return True

    def git_commit_and_push(self, date: str) -> bool:
        """
        Optional automatic git commit & push

        Args:
            date: Date string

        Returns:
            Success flag
        """
        import subprocess
        import os

        try:
            # Change to frontend project folder
            os.chdir(self.frontend_root)

            logger.info(f"📤 Git operations...")

            # Git add
            subprocess.run(['git', 'add', 'public/'], check=True, capture_output=True)
            logger.info(f"   ✅ git add public/")

            # Git commit
            commit_msg = f"Update daily content for {date}"
            result = subprocess.run(
                ['git', 'commit', '-m', commit_msg],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                logger.info(f"   ✅ git commit: {commit_msg}")
            else:
                if "nothing to commit" in result.stdout:
                    logger.info(f"   ℹ️ No changes to commit")
                    return True
                else:
                    logger.warning(f"   ⚠️ git commit failed: {result.stderr}")
                    return False

            # Git push
            subprocess.run(['git', 'push'], check=True, capture_output=True)
            logger.info(f"   ✅ git push")

            logger.info(f"")
            logger.info(f"   🎉 Changes pushed to GitHub!")
            logger.info(f"   🔄 Lovable will auto-deploy in ~30s\n")

            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"   ❌ Git operation failed: {e}")
            logger.info(f"   💡 You may need to manually commit and push")
            return False

        except Exception as e:
            logger.error(f"   ❌ Unexpected error: {e}")
            return False

    def sync_all(self, date: Optional[str] = None, podcast_path: Optional[Path] = None,
                 auto_deploy: bool = False) -> bool:
        """
        Sync all files

        Args:
            date: Date string
            podcast_path: Path to podcast file
            auto_deploy: Whether to auto git push
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        logger.info("="*80)
        logger.info("🚀 Starting Full Sync")
        logger.info("="*80)
        logger.info(f"📅 Date: {date}\n")

        # Sync JSON
        json_success = self.sync_daily_data(date)
        
        # Sync Email Content
        email_success = self.sync_email_content(date)

        # Sync Podcast
        podcast_success = self.sync_podcast(date, podcast_path)

        # Auto deploy (if enabled)
        git_success = False
        if auto_deploy and json_success:
            git_success = self.git_commit_and_push(date)

        # Summary
        logger.info("="*80)
        logger.info("📋 Sync Summary")
        logger.info("="*80)
        logger.info(f"JSON data:  {'✅ Success' if json_success else '❌ Failed'}")
        logger.info(f"Email data: {'✅ Success' if email_success else '⚠️ Not found'}")
        logger.info(f"Podcast:    {'✅ Success' if podcast_success else '⚠️ Not found'}")
        if auto_deploy:
            logger.info(f"Git push:   {'✅ Success' if git_success else '⚠️ Skipped'}")

        if json_success:
            logger.info(f"\n🌐 Next Steps:")
            logger.info(f"="*80)

            if not podcast_success:
                logger.info(f"1. ⚠️ Upload podcast manually:")
                logger.info(f"   Copy to: {self.frontend_podcasts}/")
                logger.info(f"   Filename: podcast_{date}.mp3 (or .m4a)")
                logger.info(f"")

            if not auto_deploy:
                logger.info(f"2. 🚢 Deploy manually:")
                logger.info(f"   cd \"{self.frontend_root}\"")
                logger.info(f"   git add public/")
                logger.info(f"   git commit -m \"Update content for {date}\"")
                logger.info(f"   git push")
                logger.info(f"")
                logger.info(f"   Or next time run with --deploy flag for auto-push")
                logger.info(f"")

            if auto_deploy and git_success:
                logger.info(f"2. ✅ Already deployed!")
                logger.info(f"   GitHub: Changes pushed")
                logger.info(f"   Lovable: Will auto-deploy in ~30s")
                logger.info(f"")

            logger.info(f"3. 🎉 Done!")

        logger.info("="*80 + "\n")

        return json_success


def main():
    """Command-line entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description='Sync backend outputs to Lovable frontend (Pre-configured paths)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage (sync today's data)
  python scripts/sync_to_frontend.py

  # Specify date
  python scripts/sync_to_frontend.py --date 2025-10-24

  # Specify podcast file
  python scripts/sync_to_frontend.py --podcast "C:/Users/E14/Downloads/Audio Overview.m4a"

  # Auto git commit and push
  python scripts/sync_to_frontend.py --deploy

  # Full example: specify all options
  python scripts/sync_to_frontend.py \\
    --date 2025-10-24 \\
    --podcast "C:/Users/E14/Downloads/Audio Overview.m4a" \\
    --deploy

Configured paths:
  Backend:  C:\\Users\\E14\\OneDrive - The Hong Kong Polytechnic University\\作业\\25-26 sem1\\Capstone Project\\Daily Finance
  Frontend: C:\\Users\\E14\\OneDrive - The Hong Kong Polytechnic University\\作业\\25-26 sem1\\Capstone Project\\Daily_Finance_Podcast
        """
    )

    parser.add_argument(
        '--date',
        help='Date to sync (YYYY-MM-DD), default: today',
        metavar='DATE'
    )

    parser.add_argument(
        '--podcast',
        help='Path to podcast file (optional, will auto-detect if not provided)',
        metavar='FILE'
    )

    parser.add_argument(
        '--deploy',
        action='store_true',
        help='Automatically git commit and push after sync'
    )

    args = parser.parse_args()

    try:
        # Run sync
        syncer = FrontendSync()

        podcast_path = Path(args.podcast) if args.podcast else None

        success = syncer.sync_all(
            date=args.date,
            podcast_path=podcast_path,
            auto_deploy=args.deploy
        )

        sys.exit(0 if success else 1)

    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()