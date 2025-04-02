import asyncio
from app.scraper import ReviewScraper

async def test_scraper():
    scraper = ReviewScraper()
    query = "Pulp Fiction"
    
    print(f"Test du scraper avec la requête: {query}")
    
    async with aiohttp.ClientSession() as session:
        # Test IMDb
        print("\nTest IMDb:")
        imdb_reviews = await scraper.search_imdb_reviews(query, session)
        print(f"Nombre d'avis IMDb trouvés: {len(imdb_reviews)}")
        if imdb_reviews:
            print("\nPremier avis IMDb:")
            print(f"Titre: {imdb_reviews[0].title}")
            print(f"Auteur: {imdb_reviews[0].author}")
            print(f"Date: {imdb_reviews[0].date}")
            print(f"Sentiment: {imdb_reviews[0].sentiment}")
            print(f"Confiance: {imdb_reviews[0].confidence}%")
        
        # Test SensCritique
        print("\nTest SensCritique:")
        sc_reviews = await scraper.search_senscritique_reviews(query, session)
        print(f"Nombre d'avis SensCritique trouvés: {len(sc_reviews)}")
        if sc_reviews:
            print("\nPremier avis SensCritique:")
            print(f"Titre: {sc_reviews[0].title}")
            print(f"Auteur: {sc_reviews[0].author}")
            print(f"Date: {sc_reviews[0].date}")
            print(f"Sentiment: {sc_reviews[0].sentiment}")
            print(f"Confiance: {sc_reviews[0].confidence}%")

if __name__ == "__main__":
    import aiohttp
    asyncio.run(test_scraper()) 