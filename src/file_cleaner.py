# src/file_cleaner.py
"""
Automatically clean files older than 7 days
Supports multiple file naming formats
"""

import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict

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
        self.backend_raw = backend_root / 'data' / 'raw'
        self.backend_processed = backend_root / 'data' / 'processed'
        self.frontend_data = frontend_root / 'public' / 'data'
        self.frontend_podcasts = frontend_root / 'public' / 'podcasts'
        self.frontend_email = frontend_root / 'public' / 'email'

        self.days_to_keep = days_to_keep
        self.cutoff_date = datetime.now() - timedelta(days=days_to_keep)

        logger.info(f"✅ FileCleaner initialized (keep last {days_to_keep} days)")

    def extract_date_from_filename(self, filename: str) -> datetime:
        """
        Extract date from filename

        Supported formats:
        - daily_data_2025-10-24.json → 2025-10-24
        - news_raw_20251024_123456.json → 2025-10-24
        - analyzed_20251024_123456.json → 2025-10-24
        - podcast_2025-10-24.mp3 → 2025-10-24

        Args:
            filename: File name (without path)

        Returns:
            datetime object

        Raises:
            ValueError: Cannot parse date
        """
        # Remove extension
        name = Path(filename).stem

        # Split by underscore
        parts = name.split('_')

        # Try to find date part
        for part in parts:
            # Try YYYY-MM-DD format
            if len(part) == 10 and part.count('-') == 2:
                try:
                    return datetime.strptime(part, '%Y-%m-%d')
                except ValueError:
                    continue

            # Try YYYYMMDD format
            if len(part) == 8 and part.isdigit():
                try:
                    return datetime.strptime(part, '%Y%m%d')
                except ValueError:
                    continue

        raise ValueError(f"Cannot extract date from: {filename}")

    def clean_directory(self, directory: Path, pattern: str) -> List[Path]:
        """
        Clean expired files in a directory

        Args:
            directory: Directory path
            pattern: File name pattern (e.g. "daily_data_*.json")

        Returns:
            List of deleted files
        """
        if not directory.exists():
            logger.warning(f"  ⚠️ Directory not found: {directory}")
            return []

        deleted_files = []

        for file in directory.glob(pattern):
            try:
                # Extract date
                file_date = self.extract_date_from_filename(file.name)

                # Check if expired
                if file_date < self.cutoff_date:
                    file.unlink()
                    deleted_files.append(file)
                    logger.info(f"  🗑️ Deleted: {file.name} (date: {file_date.strftime('%Y-%m-%d')})")
                else:
                    logger.debug(f"  ✓ Kept: {file.name} (date: {file_date.strftime('%Y-%m-%d')})")

            except ValueError as e:
                logger.warning(f"  ⏭️ Skipped (invalid date): {file.name}")
            except Exception as e:
                logger.error(f"  ❌ Error processing {file.name}: {e}")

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
        logger.info(f"Cutoff date: {self.cutoff_date.strftime('%Y-%m-%d')}")
        logger.info(f"Files before this date will be deleted\n")

        stats = {
            'backend_raw': 0,
            'backend_processed_analyzed': 0,
            'backend_processed_ranked': 0,
            'backend_outputs_json': 0,
            'backend_outputs_email': 0,
            'backend_outputs_reports': 0,
            'backend_outputs_scripts': 0,
            'backend_outputs_audio': 0,
            'frontend_json': 0,
            'frontend_audio': 0,
            'frontend_email': 0
        }

        # ===== Backend raw/ cleanup =====
        logger.info("📂 Cleaning backend raw data...")
        stats['backend_raw'] = len(self.clean_directory(
            self.backend_raw, 'news_raw_*.json'
        ))

        # ===== Backend processed/ cleanup =====
        logger.info("\n📂 Cleaning backend processed data...")
        stats['backend_processed_analyzed'] = len(self.clean_directory(
            self.backend_processed, 'analyzed_*.json'
        ))
        stats['backend_processed_ranked'] = len(self.clean_directory(
            self.backend_processed, 'ranked_stories_*.json'
        ))

        # Progress folder
        progress_dir = self.backend_processed / 'progress'
        if progress_dir.exists():
            logger.info("📂 Cleaning backend progress data...")
            stats['backend_processed_progress'] = len(self.clean_directory(
                progress_dir, 'analysis_progress_*.json'
            ))

        # ===== Backend outputs/ cleanup =====
        logger.info("\n📂 Cleaning backend outputs...")
        stats['backend_outputs_json'] = len(self.clean_directory(
            self.backend_outputs, 'daily_data_*.json'
        )) + len(self.clean_directory(
            self.backend_outputs, 'pipeline_stats_*.json'
        ))

        stats['backend_outputs_email'] = len(self.clean_directory(
            self.backend_outputs, 'email_*.json'
        ))

        stats['backend_outputs_reports'] = len(self.clean_directory(
            self.backend_outputs, 'daily_report_*.md'
        )) + len(self.clean_directory(
            self.backend_outputs, 'email_content_*.html'
        )) + len(self.clean_directory(
            self.backend_outputs, 'source_urls_*.txt'
        ))

        stats['backend_outputs_scripts'] = len(self.clean_directory(
            self.backend_outputs, 'podcast_script_*.txt'
        ))
        stats['backend_outputs_audio'] = len(self.clean_directory(
            self.backend_outputs, 'podcast_*.mp3'
        )) + len(self.clean_directory(
            self.backend_outputs, 'podcast_*.m4a'
        ))

        # ===== Frontend cleanup =====
        logger.info("\n📂 Cleaning frontend files...")
        stats['frontend_json'] = len(self.clean_directory(
            self.frontend_data, 'daily_data_*.json'
        ))
        stats['frontend_audio'] = len(self.clean_directory(
            self.frontend_podcasts, 'podcast_*.mp3'
        )) + len(self.clean_directory(
            self.frontend_podcasts, 'podcast_*.m4a'
        ))
        stats['frontend_email'] = len(self.clean_directory(
            self.frontend_email, 'email_*.json'
        ))

        # ===== Summary =====
        total_deleted = sum(stats.values())

        logger.info("\n" + "="*80)
        logger.info("📊 Cleanup Summary")
        logger.info("="*80)
        logger.info(f"Backend:")
        logger.info(f"  Raw data:           {stats['backend_raw']} files")
        logger.info(f"  Processed (analyze):{stats['backend_processed_analyzed']} files")
        logger.info(f"  Processed (ranked): {stats['backend_processed_ranked']} files")
        logger.info(f"  Processed (progr.): {stats.get('backend_processed_progress', 0)} files")
        logger.info(f"  Outputs (JSON):     {stats['backend_outputs_json']} files")
        logger.info(f"  Outputs (Email):    {stats['backend_outputs_email']} files")
        logger.info(f"  Outputs (Reports):  {stats['backend_outputs_reports']} files")
        logger.info(f"  Outputs (Scripts):  {stats['backend_outputs_scripts']} files")
        logger.info(f"  Outputs (Audio):    {stats['backend_outputs_audio']} files")
        logger.info(f"\nFrontend:")
        logger.info(f"  JSON data:          {stats['frontend_json']} files")
        logger.info(f"  Audio files:        {stats['frontend_audio']} files")
        logger.info(f"  Email JSON:         {stats['frontend_email']} files")
        logger.info(f"\n{'='*80}")
        logger.info(f"Total deleted:        {total_deleted} files")
        logger.info("="*80 + "\n")

        return stats


# ===== Test functions =====
def test_cleaner():
    """Test cleanup function"""
    from pathlib import Path

    # Dynamic path resolution
    SCRIPT_DIR = Path(__file__).parent
    BACKEND_ROOT = SCRIPT_DIR.parent
    FRONTEND_ROOT = BACKEND_ROOT.parent / "Daily_Finance_Podcast"

    print("\n" + "="*80)
    print("Test: Testing File Cleaner")
    print("="*80)
    print(f"Backend:  {BACKEND_ROOT}")
    print(f"Frontend: {FRONTEND_ROOT}")
    print()

    cleaner = FileCleaner(BACKEND_ROOT, FRONTEND_ROOT, days_to_keep=7)
    stats = cleaner.clean_all()

    print("\n+ Test complete!")

    return stats


def test_date_extraction():
    """Test date extraction function"""
    from pathlib import Path

    SCRIPT_DIR = Path(__file__).parent
    BACKEND_ROOT = SCRIPT_DIR.parent
    FRONTEND_ROOT = BACKEND_ROOT.parent / "Daily_Finance_Podcast"

    cleaner = FileCleaner(BACKEND_ROOT, FRONTEND_ROOT)

    test_filenames = [
        "daily_data_2025-10-24.json",
        "news_raw_20251024_123456.json",
        "analyzed_20251024_060000.json",
        "ranked_stories_20251024_061500.json",
        "podcast_2025-10-24.mp3",
        "podcast_script_2025-10-24.txt",
        "daily_report_2025-10-24.md",
    ]

    print("\n" + "="*80)
    print("Test: Testing Date Extraction")
    print("="*80)

    for filename in test_filenames:
        try:
            date = cleaner.extract_date_from_filename(filename)
            print(f"+ {filename:45} -> {date.strftime('%Y-%m-%d')}")
        except ValueError as e:
            print(f"X {filename:45} -> Failed: {e}")

    print("="*80 + "\n")


if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == '--test-dates':
        test_date_extraction()
    else:
        test_cleaner()