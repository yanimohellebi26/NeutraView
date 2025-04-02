import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Dict
import asyncio
import aiohttp
from aiohttp import ClientTimeout
import logging
from tenacity import retry, stop_after_attempt, wait_fixed
from .models import Review, UserProfile
from .summarizer import ReviewSummarizer
from .user_profile import UserProfileAnalyzer
from playwright.async_api import async_playwright

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Review:
    def __init__(self, title, content, author, date, rating, sentiment, confidence):
        self.title = title
        self.content = content
        self.author = author
        self.date = date
        self.rating = rating
        self.sentiment = sentiment
        self.confidence = confidence

    def __repr__(self):
        return f"[{self.sentiment.upper()}] {self.title} ({self.rating or 'NR'})\n{self.content[:100]}..."

class SensCritiqueScraper:
    async def get_reviews(self, query: str) -> List[Review]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(f"https://www.senscritique.com/search?q={query}", timeout=30000)

            # Attente que la page charge le contenu de recherche
            await page.wait_for_selector('.elco-product-title a', timeout=5000)
            link = await page.query_selector('.elco-product-title a')
            if not link:
                logger.warning("Aucun résultat trouvé sur SensCritique")
                return []

            href = await link.get_attribute('href')
            await page.goto(f"https://www.senscritique.com{href}/critiques", timeout=30000)
            await page.wait_for_selector('.elco-review', timeout=5000)

            html = await page.content()
            soup = BeautifulSoup(html, 'html.parser')
            review_elements = soup.select('.elco-review')

            reviews = []
            for el in review_elements[:10]:
                try:
                    title_el = el.select_one('.elco-review-title')
                    content_el = el.select_one('.elco-review-content')
                    rating_el = el.select_one('.elrua-useraction-inner')
                    author_el = el.select_one('.elco-review-author')
                    date_el = el.select_one('.elco-review-date')

                    title = title_el.text.strip() if title_el else "Avis sans titre"
                    content = content_el.text.strip() if content_el else "Contenu non disponible"
                    author = author_el.text.strip() if author_el else "Anonyme"
                    date = date_el.text.strip() if date_el else datetime.now().strftime("%d/%m/%Y")
                    rating = float(rating_el.text.strip()) if rating_el else None

                    sentiment = "positif" if rating and rating >= 7 else "négatif" if rating and rating <= 4 else "neutre"
                    confidence = abs((rating or 5) - 5) * 20 if rating else 50

                    reviews.append(Review(
                        title, content, author, date, rating, sentiment, confidence
                    ))
                except Exception as e:
                    logger.error(f"Erreur lors du parsing d'un avis : {e}")
                    continue

            await browser.close()
            return reviews

class IMDbScraper:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
        }

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(1))
    async def fetch(self, session, url):
        async with session.get(url, headers=self.headers) as resp:
            if resp.status != 200:
                raise Exception(f"HTTP {resp.status}")
            return await resp.text()

    async def get_reviews(self, query: str) -> List[Review]:
        async with aiohttp.ClientSession() as session:
            search_url = f"https://www.imdb.com/find?q={query.replace(' ', '+')}&s=tt"
            html = await self.fetch(session, search_url)
            soup = BeautifulSoup(html, "html.parser")

            first_result = (
                soup.select_one(".result_text a") or
                soup.select_one(".ipc-metadata-list-summary-item__t a") or
                soup.select_one(".ipc-metadata-list-summary-item__tc a")
            )

                if not first_result:
                logger.warning("Aucun résultat IMDb trouvé.")
                    return []
                
            title_href = first_result.get("href", "")
            title_url = f"https://www.imdb.com{title_href.strip('/')}"
            reviews_url = f"{title_url}reviews"

            reviews_html = await self.fetch(session, reviews_url)
            reviews_soup = BeautifulSoup(reviews_html, "html.parser")
            review_blocks = reviews_soup.select(".lister-item-content")
                    
                    reviews = []
            for block in review_blocks[:10]:
                try:
                    title = (block.select_one('.title') or block.select_one('.review-title'))
                    title = title.text.strip() if title else "Avis sans titre"

                    content = (block.select_one('.text') or block.select_one('.text.show-more__control'))
                    content = content.text.strip() if content else "Contenu non disponible"

                    author = (block.select_one('.display-name-link') or block.select_one('.author'))
                        author = author.text.strip() if author else "Anonyme"
                        
                    date_el = (block.select_one('.review-date') or block.select_one('.date'))
                    date = date_el.text.strip() if date_el else datetime.now().strftime("%d/%m/%Y")

                    rating_el = block.select_one('.rating-other-user-rating span')
                    rating = float(rating_el.text.strip()) if rating_el else None

                    sentiment = "positif" if rating and rating >= 7 else "négatif" if rating and rating <= 4 else "neutre"
                    confidence = abs((rating or 5) - 5) * 20 if rating else 50
                        
                        reviews.append(Review(
                        title, content, author, date, rating, sentiment, confidence
                    ))
                except Exception as e:
                    logger.error(f"Erreur parsing d'un avis : {str(e)}")
                    continue
                    
                    return reviews

class ReviewScraper:
    def __init__(self):
        self.imdb_scraper = IMDbScraper()
        self.senscritique_scraper = SensCritiqueScraper()
        self.user_profiles = {}
        self.summarizer = ReviewSummarizer()
        self.profile_analyzer = UserProfileAnalyzer()
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

    async def search_reviews(self, query: str, max_results: int = 10) -> Dict:
        """Recherche des avis sur toutes les sources"""
        try:
            # Exécution parallèle des recherches
            tasks = [
                self.imdb_scraper.get_reviews(query),
                self.senscritique_scraper.get_reviews(query)
            ]
            
            results = await asyncio.gather(*tasks)
            
            # Fusion et tri des résultats
            all_reviews = []
            for source_reviews in results:
                all_reviews.extend(source_reviews)
            
            # Tri par confiance et limitation du nombre de résultats
            all_reviews.sort(key=lambda x: x.confidence, reverse=True)
            selected_reviews = all_reviews[:max_results]
            
            # Récupération des profils utilisateurs
            user_profiles = {}
            for review in selected_reviews:
                if review.author not in user_profiles:
                    # Regroupement des avis par auteur
                    author_reviews = [r for r in all_reviews if r.author == review.author]
                    # Création du profil
                    user_profiles[review.author] = self.profile_analyzer.build_user_profile(
                        author_reviews,
                        "IMDb" if "IMDb" in [r.source for r in author_reviews] else "SensCritique"
                    )
            
            # Association des profils aux avis
            for review in selected_reviews:
                if review.author in user_profiles:
                    review.user_profile = user_profiles[review.author]
            
            # Génération du résumé
            summary = self.summarizer.summarize_reviews(selected_reviews, user_profiles)
            
            return {
                "reviews": selected_reviews,
                "summary": summary,
                "user_profiles": user_profiles
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la recherche des avis : {str(e)}")
            return {}

    async def get_user_profile_imdb(self, username: str, session: aiohttp.ClientSession) -> UserProfile:
        """Récupère le profil d'un utilisateur IMDb"""
        try:
            if username in self.user_profiles:
                return self.user_profiles[username]

            url = f"https://www.imdb.com/user/{username}/reviews"
            async with session.get(url, headers=self.headers) as response:
                if response.status != 200:
                    return None

                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')

                # Récupération de l'historique des avis
                review_elements = soup.select('.lister-item-content')
                reviews = []
                total_rating = 0
                sentiment_count = {"positif": 0, "neutre": 0, "négatif": 0}
                genres = {}

                for element in review_elements:
                    # Extraction des informations de l'avis
                    title = element.select_one('.title')
                    title = title.text.strip() if title else "Avis sans titre"

                    content = element.select_one('.content .text')
                    content = content.text.strip() if content else "Contenu non disponible"

                    rating = element.select_one('.rating-other-user-rating span')
                    rating = float(rating.text.strip()) if rating else 0.0
                    total_rating += rating

                    # Extraction du genre (nécessite une requête supplémentaire)
                    movie_url = element.select_one('.title a')['href']
                    async with session.get(f"https://www.imdb.com{movie_url}", headers=self.headers) as movie_response:
                        if movie_response.status == 200:
                            movie_html = await movie_response.text()
                            movie_soup = BeautifulSoup(movie_html, 'html.parser')
                            genre_elements = movie_soup.select('.subtext a')
                            for genre in genre_elements[:-1]:  # Le dernier élément est la durée
                                genre_text = genre.text.strip()
                                genres[genre_text] = genres.get(genre_text, 0) + 1

                    # Détermination du sentiment
                    sentiment = "positif" if rating >= 7 else "négatif" if rating <= 4 else "neutre"
                    sentiment_count[sentiment] += 1

                    reviews.append(Review(
                        title=title,
                        content=content,
                        author=username,
                        date=datetime.now(),
                        rating=rating,
                        sentiment=sentiment,
                        confidence=min(abs(rating - 5) / 5, 1.0)
                    ))

                # Création du profil utilisateur
                total_reviews = len(reviews)
                average_rating = total_rating / total_reviews if total_reviews > 0 else 0
                favorite_genres = sorted(genres.items(), key=lambda x: x[1], reverse=True)[:3]
                favorite_genres = [genre[0] for genre in favorite_genres]

                # Analyse des traits de personnalité basée sur les avis
                personality_traits = {
                    "critique": sentiment_count["négatif"] / total_reviews if total_reviews > 0 else 0,
                    "enthousiaste": sentiment_count["positif"] / total_reviews if total_reviews > 0 else 0,
                    "neutre": sentiment_count["neutre"] / total_reviews if total_reviews > 0 else 0,
                    "détaillé": sum(1 for r in reviews if len(r.content.split()) > 100) / total_reviews if total_reviews > 0 else 0
                }

                profile = UserProfile(
                    username=username,
                    source="IMDb",
                    total_reviews=total_reviews,
                    average_rating=average_rating,
                    sentiment_distribution=sentiment_count,
                    favorite_genres=favorite_genres,
                    review_history=reviews,
                    personality_traits=personality_traits
                )

                self.user_profiles[username] = profile
                return profile

        except Exception as e:
            print(f"Erreur lors de la récupération du profil IMDb: {str(e)}")
            return None

    async def get_user_profile_senscritique(self, username: str, session: aiohttp.ClientSession) -> UserProfile:
        """Récupère le profil d'un utilisateur SensCritique"""
        try:
            if username in self.user_profiles:
                return self.user_profiles[username]

            url = f"https://www.senscritique.com/{username}/collection"
            async with session.get(url, headers=self.headers) as response:
                if response.status != 200:
                    return None

                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')

                # Récupération de l'historique des avis
                review_elements = soup.select('.elco-collection-item')
                reviews = []
                total_rating = 0
                sentiment_count = {"positif": 0, "neutre": 0, "négatif": 0}
                genres = {}

                for element in review_elements:
                    # Extraction des informations de l'avis
                    title = element.select_one('.elco-title a')
                    title = title.text.strip() if title else "Avis sans titre"

                    rating = element.select_one('.elrua-useraction-inner')
                    rating = float(rating.text.strip()) if rating else 0.0
                    total_rating += rating

                    # Extraction du genre
                    genre_elements = element.select('.elco-product-type')
                    for genre in genre_elements:
                        genre_text = genre.text.strip()
                        genres[genre_text] = genres.get(genre_text, 0) + 1

                    # Détermination du sentiment
                    sentiment = "positif" if rating >= 7 else "négatif" if rating <= 4 else "neutre"
                    sentiment_count[sentiment] += 1

                    reviews.append(Review(
                        title=title,
                        content="",  # Le contenu complet nécessite une requête supplémentaire
                    author=username,
                        date=datetime.now(),
                    rating=rating,
                        sentiment=sentiment,
                    confidence=min(abs(rating - 5) / 5, 1.0)
                    ))

                # Création du profil utilisateur
                total_reviews = len(reviews)
                average_rating = total_rating / total_reviews if total_reviews > 0 else 0
                favorite_genres = sorted(genres.items(), key=lambda x: x[1], reverse=True)[:3]
                favorite_genres = [genre[0] for genre in favorite_genres]

                # Analyse des traits de personnalité
                personality_traits = {
                    "critique": sentiment_count["négatif"] / total_reviews if total_reviews > 0 else 0,
                    "enthousiaste": sentiment_count["positif"] / total_reviews if total_reviews > 0 else 0,
                    "neutre": sentiment_count["neutre"] / total_reviews if total_reviews > 0 else 0
                }

                profile = UserProfile(
                    username=username,
                    source="SensCritique",
                    total_reviews=total_reviews,
                    average_rating=average_rating,
                    sentiment_distribution=sentiment_count,
                    favorite_genres=favorite_genres,
                    review_history=reviews,
                    personality_traits=personality_traits
                )

                self.user_profiles[username] = profile
                return profile

        except Exception as e:
            print(f"Erreur lors de la récupération du profil SensCritique: {str(e)}")
            return None
