# src/report_generator.py
"""
Step 4: Report Generator
Functionality: Converts ranked stories into usable output formats
- Markdown report (for NotebookLM podcast generation)
- JSON data (for website display)
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ReportGenerator:
    def __init__(self, output_dir: str = 'data/outputs'):
        """
        Initialize the report generator
        
        Args:
            output_dir: Output directory
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"✅ ReportGenerator initialized (output_dir={output_dir})")

    def generate_source_urls_txt(self, ranked_df: pd.DataFrame, date: Optional[str] = None) -> str:
        """
        Generate a plain-text list of URLs (for NotebookLM)
        
        Args:
            ranked_df: Ranked stories DataFrame
            date: Date (defaults to today)
            
        Returns:
            Plain-text content (one URL per line)
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        logger.info(f"🔗 Generating source-URL list for NotebookLM...")
        
        # Extract all URLs
        urls = []
        for idx, story in ranked_df.iterrows():
            url = story.get('link', '')
            if url and url.startswith('http'):  # Ensure valid URL
                urls.append(url)
        
        # Build plain text (one URL per line)
        txt_content = '\n'.join(urls)
        
        logger.info(f"  ✅ Generated {len(urls)} source URLs")
        
        return txt_content

    def save_source_urls_txt(self, txt_content: str, date: Optional[str] = None) -> Path:
        """
        Save the URL-list text file
        
        Returns:
            File path
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        filename = f"source_urls_{date}.txt"
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(txt_content)
        
        logger.info(f"✅ Source URLs saved: {filepath}")
        
        return filepath
    
    def generate_markdown_report(self, ranked_df: pd.DataFrame, 
                                 date: Optional[str] = None) -> str:
        """
        Generate a Markdown report (optimized for NotebookLM)
        
        Args:
            ranked_df: Ranked stories DataFrame
            date: Date (default is today)

        Returns:
            Markdown text
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        logger.info(f"📝 Generating Markdown report for {len(ranked_df)} stories...")

        # ===== Report Header =====
        report = f"""# Daily Market Insights - {date}

> **Daily Finance Podcast** - Discover interesting connections between global events and markets

---

## 📋 Today's Overview

Today we identified **{len(ranked_df)}** global events that may seem unrelated to the financial markets, but could actually impact stock and commodity prices.

These stories remind us: **Everything happening in the world can influence the markets in some way.**

---

"""

        # ===== Detailed Analysis for Each Story =====
        for idx, story in ranked_df.iterrows():
            rank = story.get('rank', idx + 1)

            # Story title and basic information
            report += f"""## 📰 Story {rank}: {story['title']}

### Basic Information
- **Source**: {story['source']}
- **Published**: {story.get('published', 'N/A')}
- **Link**: [{story['source']}]({story['link']})
- **Overall Score**: {story.get('total_score', 0):.1f}/10

---

### 📖 Event Description

{story.get('description', 'No description available')}

---

### 🔗 Market Connection Analysis

#### Causal Reasoning Chain

{story.get('reasoning_chain', 'No reasoning chain available')}

---

### 💡 Layman Explanation

{story.get('layman_explanation', 'No layman explanation available')}

---

### 📊 Impact Scope

**Affected Industries**:
"""

            # Affected Sectors
            sectors = story.get('affected_sectors', [])
            if isinstance(sectors, list) and sectors:
                for sector in sectors:
                    report += f"- {sector}\n"
            else:
                report += "- No data available\n"
            
            report += "\n**Affected Companies**:\n"
            
            # Affected Companies
            companies = story.get('affected_companies', [])
            if isinstance(companies, list) and companies:
                for company in companies:
                    report += f"- {company}\n"
            else:
                report += "- No data available\n"
            
            # Impact Direction
            impact_direction = story.get('impact_direction', 'neutral')
            impact_emoji = {
                'positive': '📈 Positive Impact',
                'negative': '📉 Negative Impact',
                'neutral': '➡️ Neutral Impact',
                'mixed': '🔀 Mixed Impact'
            }.get(impact_direction, '➡️ Unknown')

            report += f"\n**Expected Impact Direction**: {impact_emoji}\n"
            
            # Score Details
            report += f"""
---

### 🎯 Score Details

| Dimension | Score | Description |
|-----------|-------|-------------|
| Market Relevance | {story.get('relevance_score', 0):.1f}/10 | AI-analyzed market impact level |
| Novelty | {story.get('novelty_score', 0):.1f}/10 | Unexpectedness of the connection |
| Impact Scope | {story.get('impact_score', 0):.1f}/10 | Number of companies and sectors involved |
| Timeliness | {story.get('timeliness_score', 0):.1f}/10 | Freshness of the news |
| **Total Score** | **{story.get('total_score', 0):.1f}/10** | Weighted average |

---

"""
        
        # ===== Report Footer =====
        report += f"""## 💭 Today's Insights

From today's analysis, we can see:

1. **In the age of globalization, events in any region can affect markets through supply chains**
   - Example: Weather in Brazil affects global coffee prices, which in turn impacts Starbucks' profits

2. **Seemingly unrelated news often hides investment opportunities**
   - Political events, natural disasters, and tech breakthroughs can all trigger market volatility

3. **Understanding causality is more valuable than following trends**
   - Knowing "why" is more important than knowing "up or down"

---

## ⚠️ Risk Disclaimer

**This analysis is for educational and entertainment purposes only and does not constitute investment advice.**

Investing involves risks. Make decisions cautiously. Any investment decision should be based on your own research and advice from a qualified financial advisor.

---

## 📎 References

Here are all the original news links for today:

"""
        
        # Add all original links
        for idx, story in ranked_df.iterrows():
            rank = story.get('rank', idx + 1)
            report += f"{rank}. [{story['title']}]({story['link']}) - {story['source']}\n"
        
        report += f"""
---

## 📧 About Us

**Daily Finance Podcast** is an AI-powered daily financial analysis project designed to help non-professional investors understand:
- How global events affect markets
- The causal logic behind the news
- How to discover investment opportunities

Every morning, we select the most valuable market insights for you.

---

*Report generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        
        return report
    
    def generate_website_data(self, ranked_df: pd.DataFrame, 
                             podcast_filename: Optional[str] = None,
                             date: Optional[str] = None) -> Dict:
        """
        Generate JSON data for the website
        
        Args:
            ranked_df: Ranked stories DataFrame
            podcast_filename: Podcast filename (if already generated)
            date: Date (default is today)
            
        Returns:
            JSON data dictionary
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        if podcast_filename is None:
            podcast_filename = f"podcast_{date}.mp3"
        
        logger.info(f"🌐 Generating website data for {len(ranked_df)} stories...")
        
        # Build data structure
        data = {
            "date": date,
            "generated_at": datetime.now().isoformat(),
            "podcast_url": f"/podcasts/{podcast_filename}",
            "podcast_duration": "15:00",  # Placeholder, actual duration should be extracted from MP3
            "total_stories": len(ranked_df),
            "stories": []
        }
        
        # Add each story
        for idx, story in ranked_df.iterrows():
            story_data = {
                "id": int(story.get('rank', idx + 1)),
                "rank": int(story.get('rank', idx + 1)),
                "title": story['title'],
                "source": story['source'],
                "source_url": story['link'],
                "published": story.get('published', ''),
                "category": story.get('category', 'general'),
                
                # Analysis results
                "reasoning_chain": story.get('reasoning_chain', ''),
                "layman_explanation": story.get('layman_explanation', ''),
                "affected_companies": story.get('affected_companies', []),
                "affected_sectors": story.get('affected_sectors', []),
                "impact_direction": story.get('impact_direction', 'neutral'),
                
                # Scores
                "scores": {
                    "total": float(story.get('total_score', 0)),
                    "relevance": float(story.get('relevance_score', 0)),
                    "novelty": float(story.get('novelty_score', 0)),
                    "impact": float(story.get('impact_score', 0)),
                    "timeliness": float(story.get('timeliness_score', 0))
                }
            }
            
            data["stories"].append(story_data)
        
        # Add statistics
        data["statistics"] = {
            "average_score": float(ranked_df['total_score'].mean()),
            "top_story_score": float(ranked_df.iloc[0]['total_score']),
            "total_companies": len(set(
                company 
                for companies in ranked_df['affected_companies'] 
                if isinstance(companies, list)
                for company in companies
            )),
            "total_sectors": len(set(
                sector 
                for sectors in ranked_df['affected_sectors'] 
                if isinstance(sectors, list)
                for sector in sectors
            ))
        }
        
        return data
    
    def save_markdown_report(self, report: str, date: Optional[str] = None) -> Path:
        """
        Save Markdown report
        
        Returns:
            File path
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        filename = f"daily_report_{date}.md"
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"✅ Markdown report saved: {filepath}")
        
        return filepath
    
    def save_website_data(self, data: Dict, date: Optional[str] = None) -> Path:
        """
        Save website data
        
        Returns:
            File path
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        filename = f"daily_data_{date}.json"
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Website data saved: {filepath}")
        
        return filepath
    
    def generate_email_content(self, ranked_df: pd.DataFrame, 
                               podcast_url: Optional[str] = None,
                               date: Optional[str] = None) -> str:
        """
        Generate email notification content (HTML format)
        
        Args:
            ranked_df: Ranked stories
            podcast_url: Podcast link
            date: Date
            
        Returns:
            HTML email content
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        if podcast_url is None:
            podcast_url = "https://yourwebsite.com/podcast "
        
        # Get Top 3 stories
        top_3 = ranked_df.head(3)
        
        email_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                   color: white; padding: 30px; text-align: center; border-radius: 10px; }}
        .story {{ background: #f8f9fa; padding: 20px; margin: 20px 0; border-radius: 8px; 
                 border-left: 4px solid #667eea; }}
        .story-title {{ font-size: 18px; font-weight: bold; color: #2c3e50; margin-bottom: 10px; }}
        .story-explanation {{ color: #555; font-size: 14px; line-height: 1.8; }}
        .companies {{ background: #e8f4f8; padding: 10px; border-radius: 5px; margin-top: 10px; }}
        .cta-button {{ display: inline-block; background: #667eea; color: white; 
                       padding: 15px 30px; text-decoration: none; border-radius: 5px; 
                       margin: 20px 0; font-weight: bold; }}
        .footer {{ text-align: center; color: #999; font-size: 12px; margin-top: 40px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎙️ Today's Podcast is Live</h1>
            <p>Daily Finance Podcast - {date}</p>
        </div>
        
        <p style="font-size: 16px; margin: 30px 0;">
            Good morning! Today we selected <strong>{len(ranked_df)}</strong> interesting market stories for you.
            Here are the top 3 worth watching:
        </p>
"""
        
        # Add Top 3 stories
        for idx, story in top_3.iterrows():
            rank = story.get('rank', idx + 1)
            companies = story.get('affected_companies', [])
            companies_str = ', '.join(companies[:3]) if isinstance(companies, list) else 'None'
            
            email_html += f"""
        <div class="story">
            <div class="story-title">#{rank}. {story['title']}</div>
            <div class="story-explanation">
                💡 {story.get('layman_explanation', 'No explanation available')}
            </div>
            <div class="companies">
                <strong>Related Companies:</strong> {companies_str}
            </div>
        </div>
"""
        
        email_html += f"""
        <div style="text-align: center;">
            <a href="{podcast_url}" class="cta-button">
                🎧 Listen to Full Podcast Now
            </a>
        </div>
        
        <p style="margin-top: 30px; color: #666;">
            Want to know more details? Our AI host will explain the market logic behind each story in today's podcast.
        </p>
        
        <div class="footer">
            <p>This is your subscribed Daily Finance Podcast daily update notification</p>
            <p><a href="https://yourwebsite.com/unsubscribe " style="color: #999;">Unsubscribe</a></p>
            <p>© 2025 Daily Finance Podcast. All rights reserved.</p>
        </div>
    </div>
</body>
</html>
"""
        
        return email_html
    
    def generate_email_json(self, ranked_df: pd.DataFrame, 
                           podcast_url: Optional[str] = None,
                           date: Optional[str] = None) -> Dict:
        """
        Generate JSON content for email (for Frontend Edge Function)
        
        Args:
            ranked_df: Ranked stories
            podcast_url: Podcast link
            date: Date
            
        Returns:
            JSON dictionary with subject, preview, and html
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
            
        # Generate HTML content
        html_content = self.generate_email_content(ranked_df, podcast_url, date)
        
        # Create preview text (first story title)
        preview_text = "Today's financial insights"
        if not ranked_df.empty:
            first_story = ranked_df.iloc[0]
            preview_text = f"Top story: {first_story.get('title', 'Market Update')}"
            
        # Create subject
        subject = f"Daily Finance Podcast - {date} News Summary"
        
        email_data = {
            "date": date,
            "subject": subject,
            "preview_text": preview_text,
            "html_content": html_content,
            "generated_at": datetime.now().isoformat()
        }
        
        return email_data

    def save_email_json(self, data: Dict, date: Optional[str] = None) -> Path:
        """
        Save email JSON data
        
        Returns:
            File path
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        filename = f"email_{date}.json"
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Email JSON saved: {filepath}")
        
        return filepath
    
    def generate_all(self, ranked_df: pd.DataFrame, 
                    podcast_filename: Optional[str] = None,
                    date: Optional[str] = None) -> Dict[str, Path]:
        """
        Generate all formats of reports
        
        Args:
            ranked_df: Ranked stories
            podcast_filename: Podcast filename
            date: Date
            
        Returns:
            Dictionary of all file paths
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        logger.info(f"\n🚀 Generating all reports for {date}...")
        
        results = {}
        
        # 1. Markdown report
        markdown_report = self.generate_markdown_report(ranked_df, date)
        markdown_path = self.save_markdown_report(markdown_report, date)
        results['markdown'] = markdown_path
        
        # 2. Website data
        website_data = self.generate_website_data(ranked_df, podcast_filename, date)
        website_path = self.save_website_data(website_data, date)
        results['website_json'] = website_path
        
        # 3. Email content
        email_html = self.generate_email_content(ranked_df, date=date)
        email_path = self.output_dir / f"email_content_{date}.html"
        with open(email_path, 'w', encoding='utf-8') as f:
            f.write(email_html)
        results['email_html'] = email_path
        logger.info(f"✅ Email content saved: {email_path}")

        # 4. NEW: URL list TXT (for NotebookLM)
        urls_txt = self.generate_source_urls_txt(ranked_df, date)
        urls_path = self.save_source_urls_txt(urls_txt, date)
        results['source_urls_txt'] = urls_path
        
        # 5. NEW: Email JSON (for Lovable/Supabase)
        email_data = self.generate_email_json(ranked_df, date=date)
        email_json_path = self.save_email_json(email_data, date)
        results['email_json'] = email_json_path
        
        logger.info(f"\n✅ All reports generated successfully!")
        
        return results


# ===== Test Function =====
def test_report_generator():
    """
    Test report generation functionality
    """
    print("\n" + "="*80)
    print("🧪 Testing ReportGenerator")
    print("="*80 + "\n")
    
    # Create test data
    test_data = [
        {
            'rank': 1,
            'title': 'Typhoon approaches Taiwan, TSMC factories on alert',
            'source': 'BBC Asia',
            'category': 'asia',
            'description': 'Super typhoon heading to Taiwan, semiconductor factories preparing for shutdown...',
            'link': 'https://example.com/typhoon-taiwan',
            'published': '2025-10-23T09:00:00',
            'relevance_score': 9.5,
            'novelty_score': 8.0,
            'impact_score': 9.5,
            'timeliness_score': 10.0,
            'total_score': 9.15,
            'reasoning_chain': 'Typhoon → TSMC shutdown → Chip shortage → Apple/Nvidia supply chain disruption → Stock price impact',
            'affected_companies': ['TSMC', 'Apple', 'Nvidia', 'AMD'],
            'affected_sectors': ['Technology', 'Semiconductors', 'Electronics'],
            'impact_direction': 'negative',
            'layman_explanation': 'Your next iPhone might be delayed because of bad weather in Taiwan affecting chip production.'
        },
        {
            'rank': 2,
            'title': 'Brazil faces worst rainfall in 50 years, coffee regions flooded',
            'source': 'BBC World',
            'category': 'world',
            'description': 'Heavy rains in Brazil coffee-growing regions causing widespread damage...',
            'link': 'https://example.com/brazil-rain',
            'published': '2025-10-23T05:00:00',
            'relevance_score': 9.0,
            'novelty_score': 8.5,
            'impact_score': 8.0,
            'timeliness_score': 6.0,
            'total_score': 8.73,
            'reasoning_chain': 'Heavy rain → Coffee plantation damage → 15% supply reduction → Global coffee price surge → Starbucks cost increase → Potential price hikes',
            'affected_companies': ['Starbucks', 'Nestle', 'JDE Peet\'s'],
            'affected_sectors': ['Consumer Staples', 'Commodities', 'Restaurants'],
            'impact_direction': 'negative',
            'layman_explanation': 'Your morning latte is getting more expensive! Brazilian floods mean less coffee beans, higher costs for Starbucks.'
        },
        {
            'rank': 3,
            'title': 'Middle East tensions escalate, oil supply concerns',
            'source': 'Reuters',
            'category': 'world',
            'description': 'Regional conflicts raising concerns about oil supply disruptions...',
            'link': 'https://example.com/mideast-oil',
            'published': '2025-10-23T08:00:00',
            'relevance_score': 8.5,
            'novelty_score': 6.5,
            'impact_score': 8.5,
            'timeliness_score': 8.0,
            'total_score': 7.98,
            'reasoning_chain': 'Conflict escalation → Oil transport risk → Supply shortage fears → Energy price spike → Airline/Transport costs up',
            'affected_companies': ['ExxonMobil', 'Shell', 'BP', 'Delta Airlines'],
            'affected_sectors': ['Energy', 'Transportation', 'Airlines'],
            'impact_direction': 'negative',
            'layman_explanation': 'Gas prices might go up at the pump as Middle East tensions threaten oil supplies.'
        }
    ]
    
    test_df = pd.DataFrame(test_data)
    
    print(f"📊 Test data: {len(test_df)} stories\n")
    
    # Initialize generator
    generator = ReportGenerator()
    
    # Generate all reports
    results = generator.generate_all(test_df, date='2025-10-23')
    
    print("\n" + "="*80)
    print("📄 Generated Files:")
    print("="*80)
    for report_type, filepath in results.items():
        print(f"  ✅ {report_type}: {filepath}")
    
    # Show preview of Markdown report
    print("\n" + "="*80)
    print("📝 Markdown Report Preview (first 500 chars):")
    print("="*80)
    with open(results['markdown'], 'r', encoding='utf-8') as f:
        preview = f.read(500)
        print(preview)
        print("...\n(truncated)")
    
    # Show JSON structure
    print("\n" + "="*80)
    print("🌐 Website JSON Structure:")
    print("="*80)
    with open(results['website_json'], 'r', encoding='utf-8') as f:
        data = json.load(f)
        # Show structure only, not full content
        summary = {
            "date": data["date"],
            "total_stories": data["total_stories"],
            "story_count": len(data["stories"]),
            "first_story_title": data["stories"][0]["title"] if data["stories"] else None,
            "statistics": data.get("statistics", {})
        }
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    
    print("\n✅ Test complete!")
    
    return results


def test_with_real_data():
    """
    Test with real ranked data
    """
    print("\n" + "="*80)
    print("🧪 Testing with Real Ranked Data")
    print("="*80 + "\n")
    
    # Find the latest ranked file
    processed_dir = Path('data/processed')
    
    if not processed_dir.exists():
        print("❌ No processed data found. Please run story_ranker.py first.")
        return
    
    # Find the latest ranked_stories file
    ranked_files = list(processed_dir.glob('ranked_stories_*.json'))
    
    if not ranked_files:
        print("❌ No ranked_stories_*.json files found in data/processed/")
        print("💡 Run this command first: python src/story_ranker.py")
        return
    
    latest_file = max(ranked_files, key=lambda p: p.stat().st_mtime)
    print(f"📂 Loading: {latest_file}\n")
    
    # Load data
    ranked_df = pd.read_json(latest_file)
    print(f"📊 Loaded {len(ranked_df)} ranked stories\n")
    
    # Generate reports
    generator = ReportGenerator()
    results = generator.generate_all(ranked_df)
    
    print("\n" + "="*80)
    print("📄 Generated Files:")
    print("="*80)
    for report_type, filepath in results.items():
        file_size = filepath.stat().st_size / 1024  # KB
        print(f"  ✅ {report_type}: {filepath} ({file_size:.1f} KB)")
    
    print("\n" + "="*80)
    print("📋 Next Steps:")
    print("="*80)
    print(f"""
1. 📝 Upload Markdown report to NotebookLM:
   File: {results['markdown']}
   
2. 🎙️ Generate podcast in NotebookLM:
   - Create new notebook
   - Upload the markdown file
   - Click "Generate Audio Overview"
   - Wait 5-10 minutes
   - Download MP3
   
3. 🌐 Deploy to website:
   File: {results['website_json']}
   - Upload to your Lovable/Next.js project
   - Update podcast_url with actual MP3 path
   
4. 📧 Send email notification (optional):
   File: {results['email_html']}
   - Use with SendGrid/Mailgun
    """)
    
    print("✅ Test complete!")
    
    return results


if __name__ == '__main__':
    print("\n🚀 Choose test mode:")
    print("1. Test with sample data")
    print("2. Test with real ranked data")
    
    choice = input("\nEnter choice (1 or 2): ").strip()
    
    if choice == '1':
        test_report_generator()
    elif choice == '2':
        test_with_real_data()
    else:
        print("Invalid choice. Running sample test...")
        test_report_generator()