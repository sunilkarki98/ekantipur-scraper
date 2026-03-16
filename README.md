# Ekantipur Scraper (Playwright Async)

Scrapes data from `https://ekantipur.com` using **Playwright async API** (Chromium headless).

## What it scrapes

- **Entertainment (latest 5)** from `https://ekantipur.com/entertainment`
  - Fields: `title`, `image_url`, `author`, `category` (`"मनोरञ्जन"`), `source_url` (article link when available)
- **Cartoon of the day** from `https://ekantipur.com/cartoon`
  - Fields: `title`, `image_url`, `author` (cleaned to keep only the author name), `category` (`"cartoon"`), `source_url`

## Requirements

- Python **3.12+**
- Playwright (already included in `pyproject.toml`)
- Playwright browsers installed (one-time):

```bash
uv run playwright install chromium
```

## Run

```bash
uv run python scraper.py
```

The terminal output shows only status messages like:

- `Entertainment scraping started...`
- `Entertainment scraping completed.` (or `failed.`)
- `Cartoon scraping started...`
- `Cartoon scraping completed.` (or `failed.`)

## Output

- Results are saved to `output.json` (UTF-8) in the project folder.

## Notes

- **Some `image_url` values may be empty** if a listing item doesn’t include an `<img>` tag (or if the image is rendered via CSS/background-image).
- The scraper handles lazy-loaded images by checking `<img>` attributes in this order:
  - `src` → `data-src` → `data-lazy-src` → `data-original` → `srcset`

