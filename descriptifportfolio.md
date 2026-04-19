# NeutraView — Objective Cultural Reviews with AI

## Tagline
AI platform that neutralizes review bias using BERT sentiment analysis and GPT-powered spoiler-free summaries.

## Description
A full-stack platform that aggregates film, book, and series reviews, runs BERT-based sentiment analysis, and generates neutral, spoiler-free summaries via OpenAI. Features a "Find Your Story" chatbot for narrative-based recommendations, user profiling to detect reviewer archetypes (demanding critic, enthusiast, etc.), and a fully Dockerized deployment.

## Motivation
Review aggregators amplify popularity bias. NeutraView normalizes the signal, making obscure masterpieces as discoverable as blockbusters by stripping away social influence.

## Tech Stack
- **Backend**: Python, FastAPI
- **Frontend**: React, Vite, MUI (Material UI)
- **AI/ML**: BERT (Hugging Face Transformers), TextBlob, OpenAI API
- **DevOps**: Docker Compose, nginx

## Key Features
- Sentiment analysis (% positive/negative) via BERT/TextBlob on aggregated reviews
- Neutral summary generation via OpenAI with anti-spoiler prompt engineering
- "Find Your Story" chatbot: recommends from narrative descriptions
- User profiling detecting reviewer archetype and cognitive biases
- Dockerized full-stack deployment with health checks

## Skills Demonstrated
- NLP pipeline design (BERT sentiment + LLM summarization)
- Full-stack development (React + FastAPI)
- Docker orchestration with multi-service architecture
- Prompt engineering for constrained generation (anti-spoiler)
- User behavior analysis and profiling

## Category
`AI/ML` · `NLP` · `Full-Stack` · `Docker`

## Status
In Progress

## Complexity
⭐⭐⭐⭐⭐ Advanced

## Links
- GitHub: https://github.com/yanimohellebi26/NeutraView
