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

from config.settings import OPENAI_API_KEY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PodcastGenerator:
    def __init__(self, api_key: str = OPENAI_API_KEY):
        """Initialize Podcast generator"""
        self.client = OpenAI(api_key=api_key)

    def generate_script(self, ranked_df: pd.DataFrame, date: str) -> str:
        """
        Generate a conversational podcast script

        Use AI to create a dialogue between two hosts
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

        prompt = f"""You are a professional financial podcast scriptwriter. Please create a 15-20 minute conversational podcast script based on the following {len(ranked_df)} stories.

Requirements:
1. Two hosts: Alex (male, analytical) and Sarah (female, curious)
2. Natural dialogue style, questions and answers, lively and fun
3. 3-4 minutes discussion per story
4. Include opening and closing remarks
5. Explain complex concepts in simple language
6. Add light analogies and examples where appropriate

Today's stories:
{''.join(stories_summary)}

Script format:
Alex: [opening]
Sarah: [response]
...

Please generate the script directly, no additional explanations.
"""

        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a professional podcast scriptwriter who excels at creating engaging and easy-to-understand financial dialogues."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=4000
        )

        script = response.choices[0].message.content

        logger.info(f"✅ Script generated ({len(script)} characters)")

        return script

    def text_to_speech(self, script: str, output_path: Path,
                       voice: str = "alloy") -> Path:
        """
        Convert script to audio using OpenAI TTS

        Args:
            script: Script text
            output_path: Output file path
            voice: Voice option (alloy, echo, fable, onyx, nova, shimmer)

        Returns:
            Audio file path
        """
        logger.info(f"🔊 Converting text to speech...")
        logger.info(f"   Voice: {voice}")
        logger.info(f"   Output: {output_path}")

        try:
            response = self.client.audio.speech.create(
                model="tts-1-hd",  # high-quality model
                voice=voice,
                input=script,
                speed=1.0
            )

            # Save audio
            response.stream_to_file(output_path)

            # Check file size
            size_mb = output_path.stat().st_size / (1024 * 1024)
            logger.info(f"✅ Audio generated: {size_mb:.1f} MB")

            return output_path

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
        self.text_to_speech(script, audio_path, voice="nova")  # nova is female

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
        print("❌ No ranked stories found. Run story_ranker.py first.")
        return

    latest_file = max(files, key=lambda p: p.stat().st_mtime)
    print(f"📂 Loading: {latest_file}")

    ranked_df = pd.read_json(latest_file)

    # Generate Podcast
    generator = PodcastGenerator()

    result = generator.generate_podcast(
        ranked_df.head(3),  # test with 3 stories only
        output_dir=Path('data/outputs'),
        date='2025-10-24'
    )

    print(f"\n✅ Test complete!")
    print(f"Script: {result['script_path']}")
    print(f"Audio:  {result['audio_path']}")


if __name__ == '__main__':
    test_podcast_generator()