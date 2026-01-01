# UAE Tech Job Scraper

A robust, modular web scraping system to aggregate tech jobs in the UAE from Indeed.ae and Bayt.com, featuring skill-based filtering and a Streamlit dashboard.

## Features

- **Scraping Engine**: Python + Playwright (Sync API) with stealth measures.
- **Data Storage**: SQLite database (`jobs.db`) with duplicate prevention.
- **Skill Extraction**: Automatically scans job descriptions for tech keywords (Python, React, AWS, etc.).
- **Dashboard**: Streamlit app to filter jobs by Location and Skills.

## Setup

1.  **Create Virtual Environment**:
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    playwright install chromium
    ```

## Usage

### 1. Run the Scraper
This will launch a browser (non-headless by default for stealth), scrape jobs, and save them to the database.
```bash
python scraper.py
```
*Note: You can change `headless=False` to `headless=True` in `scraper.py` if running on a server without a display.*

**Important before publishing elsewhere:**
- `jobs.db` and any HTML snapshots are runtime files and should not be published to a public repository. They are included in `.gitignore`.
- Do not commit your ScrapingDog API key or any other secrets. The scraper asks for the ScrapingDog key interactively at runtime.

### 2. Run the Dashboard
Launch the web interface to view and filter jobs.
```bash
streamlit run app.py
```

## Project Structure

- `scraper.py`: Main scraping logic (Indeed & Bayt) and skill extraction.
- `database.py`: SQLite database management.
- `app.py`: Streamlit dashboard.
- `requirements.txt`: Python dependencies.
