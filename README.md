# Competitor Ad & Pricing Scraper

An AI-powered competitive intelligence tool that scrapes public product or pricing pages and uses the **Google Gemini API** with structured outputs to extract clean pricing data, promotional ad copy, and key product features—complete with an interactive **Streamlit** web dashboard.

## Features

- **Automated Web Scraping:** Fetches and cleans visible webpage text using `requests` and `BeautifulSoup4`.
- **LLM-Powered Extraction:** Uses Gemini (`google-genai`) and `Pydantic` schemas to reliably extract structured business data without fragile CSS selectors.
- **Interactive Web Dashboard:** Built with `Streamlit` to analyze URLs in real time, view extracted product cards, browse scrape history, and export reports.
- **JSON Export & History:** Automatically logs all analyzed competitors to `results.json` with one-click download options.

## Tech Stack

- **Language:** Python 3.10+
- **AI / LLM:** Google Gemini API (`google-genai`)
- **Web Scraping:** `requests`, `beautifulsoup4`
- **Data Validation:** `pydantic`
- **Frontend UI:** `streamlit`
- **Environment Management:** `python-dotenv`

## Project Structure

```text
competitor-scraper/
├── app.py              # Streamlit web interface
├── scraper.py          # Core scraping and Gemini extraction logic
├── results.json        # Saved history of extracted competitor reports
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
└── .gitignore          # Excludes .env and virtual environment files
