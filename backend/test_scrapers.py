import asyncio
from app.scrapers import ReviewScraper
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_scraper():
    scraper = ReviewScraper()
    query = "Le Petit Prince"
    
    logger.info(f"Test du scraper Babelio pour: {query}")
    
    # Test Babelio
    reviews = await scraper.babelio_scraper.get_reviews(query)
    logger.info(f"Nombre d'avis trouvés: {len(reviews)}")
    for review in reviews:
        logger.info(f"Babelio: {review}")

if __name__ == "__main__":
    asyncio.run(test_scraper()) 