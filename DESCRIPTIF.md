# NeutraView — What Reviews Say, Without the Noise

## Description

A full-stack web app that analyses the reviews of a film and presents them neutrally: how they split between
positive, neutral and negative, which points several reviewers share, which keywords keep coming back. It also
presents the story without spoilers and suggests works from a one-line wish ("Find your story").

## What it brings

A star average hides disagreement and amplifies hype. NeutraView shows the distribution instead of a single score
and keeps only what several people say, quoted from the reviews themselves.

## How it works

- The FastAPI backend gets reviews from an embedded demo catalogue (three films, fictional reviews clearly
  labelled as such) or, in live mode, from IMDb and SensCritique scrapers. Both sites currently block these
  scrapers; their parsing is tested on frozen HTML.
- Each review's sentiment comes from its rating (≥ 70 % of the scale positive, ≤ 40 % negative). A review
  without a rating goes through a small lexicon; if no judgement word is found, it is counted apart as undetermined.
- The neutral summary shows the sentiment split, the recurring keywords and the shared points: an aspect of the film
  (plot, music, characters…) judged the same way by at least two distinct reviews, praise and criticism alike, with
  the number of reviews for and against and the source quotes. It relies on a lexicon, without an LLM.
- With an OpenAI key, an LLM (`gpt-4o-mini` by default) writes the spoiler-free presentation and the
  recommendations (JSON output). Without a key, the app falls back to the catalogue sheet and keyword matching.
- The React + Vite + MUI frontend shows the sentiment bar, shared points and reviews. It can also be built as a
  fully static demo that replays real backend responses.

## Status

Working end to end in demo mode: Docker Compose, pytest suite, JS/Python parity tests, GitHub Actions CI. Live
scraping is blocked by the sites; an optional T5 abstractive summary exists in the code but is not tested.

## Tech Stack

`Python` · `FastAPI` · `Pydantic` · `OpenAI API` · `BeautifulSoup` · `React` · `Vite` · `MUI` · `Docker Compose` ·
`nginx` · `pytest` · `GitHub Actions`
