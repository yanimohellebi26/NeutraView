# NeutraView: what critics say about a film, aspect by aspect

NeutraView reads the critical response section of a film's Wikipedia article and places every named critic on an axis:
against on the left, for on the right, mixed in the middle, with one row per aspect (plot, music, acting...). Opening a mark
shows the sentence the judgement comes from.

## How it works

- FastAPI finds the film on English or French Wikipedia and offers namesakes (Dune 2021 or 1984).
- Gemini (Vertex AI) extracts {critic, outlet, quote, aspect, judgement} under a JSON schema.
- The server rejects any quote that is not in the source word for word, and any critic not named in that paragraph.
- A point is shared when at least two distinct critics agree. The summary is built from those points, with no second call.
- Visitors can paste their own reviews (2 to 20). Nothing is stored.

## Results

On ten films: 9 had enough named critics, 1 of 162 quotes was rejected, and 4 of 158 judgements were wrong on review (4 more
debatable). The review was done by the AI assistant that wrote the method, with no second annotator.

## Limits

The critics quoted on Wikipedia are an editors' selection, so the app shows no percentage and no score.

## Stack

Python, FastAPI, Gemini on Vertex AI, React, Vite, Docker Compose, GitHub Actions, Vercel.
