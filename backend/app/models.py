from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class Review(BaseModel):
    title: str
    content: str
    source: str
    date: datetime
    url: str
    sentiment: str
    confidence: float

class SearchResult(BaseModel):
    reviews: List[Review]
    total_count: int
    query: str
    execution_time: float

class SearchRequest(BaseModel):
    query: str
    max_results: Optional[int] = 10
    min_confidence: Optional[float] = 0.5
