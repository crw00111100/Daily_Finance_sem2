# config/settings.py
import os
from pathlib import Path
from dotenv import load_dotenv

# load environment variables from .env file
load_dotenv()

# project base directory
BASE_DIR = Path(__file__).parent.parent

# API keys
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY')
DEEPSEEK_BASE_URL = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')

# Data directories
DATA_DIR = BASE_DIR / 'data'
RAW_DATA_DIR = DATA_DIR / 'raw'
PROCESSED_DATA_DIR = DATA_DIR / 'processed'
OUTPUT_DIR = DATA_DIR / 'outputs'

# create necessary directories
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, OUTPUT_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# news fetching configuration
NEWS_FETCH_HOURS_BACK = 24  # fetch news from the past 24 hours
MAX_ARTICLES_PER_SOURCE = 50  # maximum articles to fetch per source

# AI analysis configuration
AI_PROVIDER = 'deepseek'
AI_MODEL = 'deepseek-chat'
AI_TEMPERATURE = 0.7
AI_MAX_TOKENS = 4096


# story selection configuration
TOP_STORIES_COUNT = 7  # select top 7 stories
MIN_RELEVANCE_SCORE = 5.0  # minimum relevance score

# timezone
TIMEZONE = 'Asia/Hong_Kong'

# logging configuration
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# ===== Podcast audio generate settings =====
TTS_PROVIDER = 'openai'  
TTS_MODEL = 'tts-1-hd'   # OpenAI high quality model
TTS_VOICE = 'nova'       # OpenAI voice option
# Optional voices: alloy, echo, fable, onyx, nova, shimmer