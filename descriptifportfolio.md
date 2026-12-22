# NeutraView — Neutral Film Review Analysis

## Tagline
Shows how a film's reviews split and what several reviewers agree on, with an optional LLM for spoiler-free
presentations and recommendations.

## Description
Full-stack app (FastAPI, React) that aggregates a film's reviews, derives each review's sentiment from its rating,
and builds a neutral summary: sentiment split, points shared by several reviews, recurring keywords.
An optional OpenAI LLM writes a spoiler-free presentation and "Find your story" recommendations. Runs without any
API key in demo mode (three films, fictional reviews clearly labelled) and as a static demo replaying real
backend responses.

## Motivation
A star average hides disagreement and amplifies hype; a distribution and the points people share are more
informative.

## Tech Stack
- **Backend**: Python, FastAPI, Pydantic, BeautifulSoup, aiohttp
- **Frontend**: React, Vite, MUI
- **AI**: OpenAI API (`gpt-4o-mini` by default, optional); optional T5 summary (untested)
- **DevOps**: Docker Compose, nginx, GitHub Actions

## Key Features
- Sentiment split per film (from ratings), shown as a labelled bar
- Neutral summary: points made by at least two distinct reviews, praise and criticism alike, with source quotes
- Spoiler-free presentation and recommendations via LLM, with offline fallbacks
- Demo mode and static demo, no key needed
- IMDb / SensCritique scrapers tested on frozen HTML (both sites currently block them)

## Skills Demonstrated
- API design with graceful degradation (LLM optional, failing sources ignored)
- Prompting for structured JSON output, tested with a mocked client
- Testable scrapers (pure HTML parsing functions)
- Full-stack delivery: Docker Compose, CI with a smoke test, static build

## Category
`AI/ML` · `NLP` · `Full-Stack`

## Status
Working in demo mode; live scraping blocked by the sites.

## Links
- GitHub: https://github.com/yanimohellebi26/NeutraView
- Demo: https://neutraview.vercel.app (static replay, no key needed)
