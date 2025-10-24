# src/file_cleaner.py
"""
Automatically delete files older than 7 days
"""

import logging
from pathlib import Path
from datetime import datetime, timedelta
import shutil
from typing import Dict, List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FileCleaner:
    def __init__(self, backend_root: Path, frontend_root: Path,
                 days_to_keep: int = 7):
        """
        Args:
            backend_root: Backend project root directory
            frontend_root: Frontend project root directory
            days_to_keep: Number of days to keep
        """
        self.backend_outputs = backend_root / 'data' / 'outputs'
        self.frontend_data = frontend_root / 'public' / 'data'
        self.frontend_podcasts = frontend_root / 'public' / 'podcasts'

        self.days_to_keep = days_to_keep
        self.cutoff_date = datetime.now() - timedelta(days=days_to_keep)

    def clean_directory(self, directory: Path, pattern: str) -> List[Path]:
        """
        Remove expired files in a directory

        Args:
            directory: Directory path
            pattern: Filename pattern (e.g. "daily_data_*.json")

        Returns:
            List of deleted files
        """
        if not directory.exists():
            return []

        deleted_files = []

        for file in directory.glob(pattern):
            try:
                # Extract date from filename
                # e.g. daily_data_2025-10-24.json → 2025-10-24
                date_str = file.stem.split('_')[-1]  # Get last part

                if len(date_str) == 10 and date_str.count('-') == 2:
                    file_date = datetime.strptime(date_str, '%Y-%m-%d')

                    if file_date < self.cutoff_date:
                        file.unlink()
                        deleted_files.append(file)
                        logger.info(f"  🗑️  Deleted: {file.name}")

            except (ValueError, IndexError) as e:
                logger.warning(f"  ⚠️  Skipped (invalid date): {file.name}")

        return deleted_files

    def clean_all(self) -> Dict[str, int]:
        """
        Clean expired files in all locations

        Returns:
            Deletion statistics
        """
        logger.info("="*80)
        logger.info("🧹 File Cleanup - Removing files older than 7 days")
        logger.info("="*80)
        logger.info(f"Cutoff date: {self.cutoff_date.strftime('%Y-%m-%d')}\n")

        stats = {
            'backend_json': 0,
            'backend_reports': 0,
            'backend_audio': 0,
            'frontend_json': 0,
            'frontend_audio': 0
        }

        # Backend cleanup
        logger.info("📂 Cleaning backend outputs...")
        stats['backend_json'] = len(self.clean_directory(
            self.backend_outputs, 'daily_data_*.json'
        ))
        stats['backend_reports'] = len(self.clean_directory(
            self.backend_outputs, 'daily_report_*.md'
        ))
        stats['backend_audio'] = len(self.clean_directory(
            self.backend_outputs, 'podcast_*.mp3'
        )) + len(self.clean_directory(
            self.backend_outputs, 'podcast_*.m4a'
        ))

        # Frontend cleanup
        logger.info("\n📂 Cleaning frontend files...")
        stats['frontend_json'] = len(self.clean_directory(
            self.frontend_data, 'daily_data_*.json'
        ))
        stats['frontend_audio'] = len(self.clean_directory(
            self.frontend_podcasts, 'podcast_*.mp3'
        )) + len(self.clean_directory(
            self.frontend_podcasts, 'podcast_*.m4a'
        ))

        # Summary
        total_deleted = sum(stats.values())

        logger.info("\n" + "="*80)
        logger.info("📊 Cleanup Summary")
        logger.info("="*80)
        logger.info(f"Backend JSON:    {stats['backend_json']} files")
        logger.info(f"Backend Reports: {stats['backend_reports']} files")
        logger.info(f"Backend Audio:   {stats['backend_audio']} files")
        logger.info(f"Frontend JSON:   {stats['frontend_json']} files")
        logger.info(f"Frontend Audio:  {stats['frontend_audio']} files")
        logger.info(f"\nTotal deleted:   {total_deleted} files")
        logger.info("="*80 + "\n")

        return stats


def test_cleaner():
    """Test cleanup function"""
    from pathlib import Path

    SCRIPT_DIR = Path(__file__).parent

    BACKEND_ROOT = SCRIPT_DIR.parent
    FRONTEND_ROOT = BACKEND_ROOT.parent / "Daily_Finance_Podcast"

    cleaner = FileCleaner(BACKEND_ROOT, FRONTEND_ROOT, days_to_keep=7)
    cleaner.clean_all()


if __name__ == '__main__':
    test_cleaner()