# NeutraView — Objective Cultural Reviews Powered by AI

## Description

A full-stack web platform that analyses reviews for films, books, and series to produce a single, bias-free summary. Instead of showing you a star rating manipulated by hype cycles, NeutraView extracts the points most reviewers actually agree on, strips the emotional language, and presents a factual overview of what the work delivers.

## What it brings

Review aggregators today amplify popularity bias — a film with 10,000 enthusiastic reviews on release week looks better than a quieter masterpiece with 200 thoughtful ones. NeutraView normalises that signal, making it equally useful for well-known blockbusters and overlooked gems. The "Find Your Story" chatbot further personalises discovery by understanding narrative preferences rather than genres.

## How it works

The FastAPI backend scrapes and fetches reviews from multiple sources, runs them through a BERT-based sentiment classifier, and orchestrates an OpenAI call to generate the neutral summary — with a prompt engineered specifically to avoid spoilers and subjective phrasing. A user profiling module analyses the writing style of past reviews to establish psychological archetypes (demanding critic, enthusiastic fan, etc.) that subtly influence how the summary is balanced. The React + Vite frontend displays results with a sentiment gauge, representative positive and negative quotes, and the full neutral summary.

## Status

🔄 Core sentiment and summarisation pipeline complete — user profiling module in development.

## Tech Stack

`Python` · `FastAPI` · `React` · `Vite` · `BERT` · `Hugging Face Transformers` · `OpenAI API` · `Docker`
