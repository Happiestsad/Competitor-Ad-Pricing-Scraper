# Competitor Ad & Pricing Scraper

A beginner-friendly Python mini-project that scrapes a webpage's visible text and uses Google Gemini (`gemini-3.5-flash-lite`) with Pydantic structured outputs to extract competitor pricing, promotional copy, and key features.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create your `.env` file from the example:
   ```bash
   copy .env.example .env
   ```
   *(On macOS/Linux: `cp .env.example .env`)*

## Usage

### Web Interface (Streamlit)
```bash
streamlit run app.py
```
Enter any competitor URL, click **Scrape & Analyze**, download the extracted JSON, and browse previous scrapes saved in `results.json`.

### Command Line (CLI)
Run with the built-in default test URL:
```bash
python scraper.py
```

Or pass any public product/pricing URL:
```bash
python scraper.py https://example.com/pricing
```

The script prints a summary in your terminal and saves the structured JSON to `results.json`.

## Sample
<div style="display:flex; gap:10px; flex-wrap: wrap;">
  <img src="Assets/a834c442-dabc-48cd-b2fc-d1b91acf735a.png" alt="Home Screen" width="400"/>
</div>
