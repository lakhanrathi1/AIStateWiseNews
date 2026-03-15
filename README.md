# India Statewise News Map

A local-first Streamlit app that fetches free RSS feeds, maps articles to Indian states, and shows statewise news on an India-focused map experience.

## Features

- Free-only stack with no paid APIs or API keys
- Curated RSS source registry with state-specific and national feeds
- Hybrid state classification using feed defaults plus article keyword matching
- Local SQLite storage for caching and filtering
- Map-first Streamlit UI with state metrics, filters, and article cards
- Manual refresh flow with stale-cache fallback

## Project Layout

```text
.
├── app.py
├── config
│   ├── sources.yaml
│   └── states.yaml
├── data
│   └── app.db
├── src
│   └── statewise_news
└── tests
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

The app stores its local cache in `data/app.db`. If feed fetching fails for some sources, the most recently cached data remains available.

## Testing

```bash
python -m unittest discover -s tests
```

## Notes

- RSS coverage is curated and best-effort. Add more feeds in `config/sources.yaml` to improve state coverage.
- Some publishers expose RSS for personal or non-commercial use only. Keep usage local/private unless you review the current publisher terms.
- State mapping rules live in `config/states.yaml`.
- The UI is in English, but RSS articles may appear in their source language.
