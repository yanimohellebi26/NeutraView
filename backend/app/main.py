from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import time
from .models import SearchRequest, SearchResult
from .scraper import ReviewScraper

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En production, remplacer par des origines spécifiques
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialiser le scraper
scraper = ReviewScraper()

@app.get("/")
def root():
    return {"message": "NeutraView API is running"}

@app.post("/api/search")
async def search(request: SearchRequest) -> SearchResult:
    try:
        start_time = time.time()
        
        # Récupérer les avis
        reviews = await scraper.search_reviews(
            query=request.query,
            max_results=request.max_results
        )
        
        # Filtrer par niveau de confiance
        filtered_reviews = [
            review for review in reviews 
            if review.confidence >= request.min_confidence
        ]
        
        execution_time = time.time() - start_time
        
        return SearchResult(
            reviews=filtered_reviews,
            total_count=len(filtered_reviews),
            query=request.query,
            execution_time=execution_time
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
