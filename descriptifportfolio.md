# NeutraView

## Tagline
What named critics say about a film, aspect by aspect, with every quote checked word for word against its source.

## Description
Type a film title: NeutraView reads its critical response section on Wikipedia, has Gemini extract each named critic's
judgements, rejects any quote that is not in the source, and draws the result on a for/against axis. Pasted reviews go
through the same pipeline.

## Tech stack
- Backend: Python, FastAPI, Pydantic, httpx
- AI: Gemini on Vertex AI, structured JSON output, server-side quote verification
- Frontend: React, Vite, plain CSS
- Delivery: Docker Compose, GitHub Actions, Vercel (static interface and Python function)

## Key figures
Ten films, 162 extracted quotes, 1 rejected; 4 of 158 judgements wrong on review (reviewed by the AI assistant that wrote
the method, no second annotator).

## Links
- GitHub: https://github.com/yanimohellebi26/NeutraView
- Demo: https://neutraview.vercel.app (live, rate limited, with three recorded films as a fallback)
