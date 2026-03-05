# src/audio_generator.py
"""
AI-driven Podcast audio generation
Use OpenAI TTS or ElevenLabs as an alternative to NotebookLM
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List
import pandas as pd
from openai import OpenAI
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent))

from config.settings import OPENAI_API_KEY, TTS_PROVIDER, TTS_VOICE

import edge_tts
import asyncio
import nest_asyncio

# Enable nested event loops for edge-tts
nest_asyncio.apply()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PodcastGenerator:
    def __init__(self, api_key: str = OPENAI_API_KEY):
        """Initialize Podcast generator"""
        self.client = OpenAI(api_key=api_key)
        self.provider = TTS_PROVIDER
        self.default_voice = TTS_VOICE

    def generate_script(self, ranked_df: pd.DataFrame, date: str) -> str:
        """
        Generate a solo podcast script

        Use AI to create an engaging monologue
        """
        logger.info(f"🎙️ Generating podcast script for {date}...")

        # Prepare story summaries
        stories_summary = []
        for idx, story in ranked_df.iterrows():
            summary = f"""
Story {story['rank']}: {story['title']}
Affected companies: {', '.join(story.get('affected_companies', [])[:3])}
Causal chain: {story.get('reasoning_chain', '')}
Layman explanation: {story.get('layman_explanation', '')}
"""
            stories_summary.append(summary)

        prompt = f"""You are Eva, a professional financial analyst and podcast host. Create a 15-20 minute solo podcast script based on the following {len(ranked_df)} stories you've personally analyzed today.

Host Profile:
- Name: Eva
- Style: Professional yet approachable, like a knowledgeable friend explaining markets over coffee
- Tone: Warm, engaging, conversational with genuine enthusiasm for uncovering market connections

Requirements:
1. Opening Introduction:
   - Greet listeners warmly
   - Introduce yourself as Eva
   - Briefly mention you've spent hours analyzing today's news to find the most important market connections
   - Express genuine hope that your insights will be helpful

2. Content Delivery:
   - Solo host format with a natural, human speaking rhythm
   - Address listeners directly using "you" and "we"
   - Spend 3-4 minutes on each story
   - Explain complex financial concepts in simple, everyday language
   - Use relatable analogies and real-world examples
   - Enforce direct, professional statements without rhetorical questions like 'Did you know?'
   - Create smooth, natural transitions between stories, avoiding clichéd transitions like 'Let's dive in'

3. Closing:
   - Warm, memorable sign-off
   - Encourage listeners to return tomorrow
   - Sign off with your name (Eva)

Today's stories:
{''.join(stories_summary)}

Script format (direct speech, first person, as if you're actually speaking):

Example opening:
"Hello everyone, and welcome to the Daily Finance Podcast. I'm Eva, and I've spent the last three hours digging through today's news to find the stories that really matter for your investments and understanding of the markets. I hope what I've uncovered will be helpful to you. Let's look at our first story..."

[Continue with natural, conversational flow throughout]

Please generate the complete script as if you're Eva speaking directly to listeners. No stage directions, no labels—just your voice.
"""

        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a warm, engaging podcast host who excels at making financial topics accessible and interesting to everyday listeners."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=4000
        )

        script = response.choices[0].message.content

        logger.info(f"✅ Script generated ({len(script)} characters)")

        return script

    async def generate_with_edge_tts_async(self, script: str, output_path: Path, voice: str) -> Path:
        """Async generation with Edge TTS"""
        communicate = edge_tts.Communicate(script, voice)
        await communicate.save(str(output_path))
        return output_path

    def generate_with_edge_tts(self, script: str, output_path: Path, voice: str) -> Path:
        """Wrapper for async Edge TTS"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        return loop.run_until_complete(self.generate_with_edge_tts_async(script, output_path, voice))

    def text_to_speech(self, script: str, output_path: Path,
                       voice: str = None) -> Path:
        """
        Convert script to audio using OpenAI TTS or Edge TTS

        Args:
            script: Script text
            output_path: Output file path
            voice: Voice option (defaults to settings)

        Returns:
            Audio file path
        """
        voice = voice or self.default_voice
        
        logger.info(f"🔊 Converting text to speech...")
        logger.info(f"   Provider: {self.provider}")
        logger.info(f"   Voice: {voice}")
        logger.info(f"   Output: {output_path}")

        try:
            if self.provider == 'edge':
                # Use Edge TTS
                # Map OpenAI voices to Edge TTS voices if needed, or use directly
                # Default to a good English voice if 'nova' is passed (which is OpenAI specific)
                if voice in ['nova', 'alloy', 'echo', 'fable', 'onyx', 'shimmer']:
                     voice = "en-US-JennyNeural" # Good default female voice
                
                self.generate_with_edge_tts(script, output_path, voice)
                
            else:
                # Use OpenAI TTS
                response = self.client.audio.speech.create(
                    model="tts-1-hd",  # high-quality model
                    voice=voice,
                    input=script,
                    speed=1.0
                )
    
                # Save audio
                response.stream_to_file(output_path)

            # Check file size
            if output_path.exists():
                size_mb = output_path.stat().st_size / (1024 * 1024)
                logger.info(f"✅ Audio generated: {size_mb:.1f} MB")
                return output_path
            else:
                raise FileNotFoundError("Audio file not created")

        except Exception as e:
            logger.error(f"❌ TTS generation failed: {e}")
            raise

    def generate_podcast(self, ranked_df: pd.DataFrame,
                         output_dir: Path, date: str = None) -> Dict:
        """
        Full pipeline: generate script + convert to speech

        Returns:
            Dict containing script and audio paths
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        logger.info(f"\n{'='*80}")
        logger.info(f"🎙️ Podcast Generation Pipeline")
        logger.info(f"{'='*80}")
        logger.info(f"Date: {date}")
        logger.info(f"Stories: {len(ranked_df)}\n")

        # 1. Generate script
        script = self.generate_script(ranked_df, date)

        # Save script
        script_path = output_dir / f"podcast_script_{date}.txt"
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(script)
        logger.info(f"💾 Script saved: {script_path}\n")

        # 2. Convert to speech
        audio_path = output_dir / f"podcast_{date}.mp3"
        self.text_to_speech(script, audio_path)  # uses default provider/voice

        logger.info(f"\n{'='*80}")
        logger.info(f"✅ Podcast Generation Complete")
        logger.info(f"{'='*80}\n")

        return {
            'script_path': script_path,
            'audio_path': audio_path,
            'date': date
        }


# ===== Test function =====
def test_podcast_generator():
    """Test audio generation"""
    from src.story_ranker import StoryRanker
    import json

    # Load test data
    test_file = Path('data/processed/ranked_stories_*.json')
    files = list(Path('data/processed').glob('ranked_stories_*.json'))

    if not files:
        print("X No ranked stories found. Run story_ranker.py first.")
        return

    latest_file = max(files, key=lambda p: p.stat().st_mtime)
    print(f">> Loading: {latest_file}")

    ranked_df = pd.read_json(latest_file)

    # Generate Podcast
    generator = PodcastGenerator()

    result = generator.generate_podcast(
        ranked_df.head(3),  # test with 3 stories only
        output_dir=Path('data/outputs'),
        date='2025-10-24'
    )

    print(f"\n+ Test complete!")
    print(f"Script: {result['script_path']}")
    print(f"Audio:  {result['audio_path']}")


if __name__ == '__main__':
    test_podcast_generator()