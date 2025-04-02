import asyncio
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_fixed
from datetime import datetime
from typing import List
import logging
from urllib.parse import quote
from playwright.async_api import async_playwright, BrowserType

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

class BabelioScraper:
    BASE_URL = "https://www.babelio.com"

    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7"
        }

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(2))
    async def fetch(self, page, url):
        logger.info(f"Navigation vers: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        # Attente supplémentaire pour le chargement complet
        await asyncio.sleep(5)
        html = await page.content()
        logger.info(f"Page chargée (taille: {len(html)} caractères)")
        return html

    async def search_book_url(self, page, query: str) -> str:
        logger.info(f"Recherche Babelio pour: {query}")
        
        # Navigation vers la page d'accueil
        await page.goto(self.BASE_URL, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(3)
        
        try:
            # Attente que le formulaire de recherche soit chargé
            search_input = await page.wait_for_selector("input[type='text']", timeout=5000)
            if not search_input:
                logger.error("Champ de recherche non trouvé")
                return None
            
            # Remplissage du champ de recherche
            await search_input.fill(query)
            await asyncio.sleep(1)
            
            # Simulation de la touche Entrée
            await search_input.press("Enter")
            await asyncio.sleep(3)
            
            # Attente que les résultats de recherche se chargent
            try:
                # Attente de différents sélecteurs possibles pour les résultats
                selectors = [
                    "div.search_result a[href*='/livres/']",
                    "div.livre a[href*='/livres/']",
                    "div.resultat a[href*='/livres/']",
                    "a[href*='/livres/']"
                ]
                
                for selector in selectors:
                    try:
                        # Attente plus longue pour le chargement des résultats
                        await page.wait_for_selector(selector, timeout=10000)
                        logger.info(f"Sélecteur trouvé: {selector}")
                        break
                    except:
                        continue
                        
            except Exception as e:
                logger.warning(f"Timeout en attendant les résultats: {e}")
            
            # Récupération du contenu HTML
            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")
            
            # Log des résultats trouvés pour debug
            all_links = soup.find_all("a", href=lambda x: x and "/livres/" in x)
            logger.info(f"Nombre de liens de livres trouvés: {len(all_links)}")
            for link in all_links[:3]:
                logger.info(f"Lien trouvé: {link.get('href')} - {link.get_text(strip=True)}")
            
            # Recherche du premier lien vers un livre avec différents sélecteurs
            selectors = [
                "div.search_result a[href*='/livres/']",
                "div.livre a[href*='/livres/']",
                "div.resultat a[href*='/livres/']",
                "a[href*='/livres/']"
            ]
            
            for selector in selectors:
                results = soup.select(selector)
                for result in results:
                    # Vérifier si le titre du livre correspond à la recherche
                    title = result.get_text(strip=True).lower()
                    if query.lower() in title:
                        url = self.BASE_URL + result.get("href") + "/critiques"
                        logger.info(f"URL des avis Babelio trouvée avec le sélecteur {selector}: {url}")
                        return url
            
            logger.warning("Livre non trouvé sur Babelio")
            return None
            
        except Exception as e:
            logger.error(f"Erreur lors de la recherche : {e}")
            return None

    async def get_reviews(self, query: str) -> List[Review]:
        async with async_playwright() as p:
            # Configuration du navigateur avec des options plus réalistes
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-features=IsolateOrigins,site-per-process',
                    '--disable-site-isolation-trials'
                ]
            )
            
            # Configuration du contexte avec des options plus réalistes
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                locale='fr-FR',
                timezone_id='Europe/Paris',
                geolocation={'latitude': 48.8566, 'longitude': 2.3522},
                permissions=['geolocation']
            )
            
            page = await context.new_page()
            
            try:
                url = await self.search_book_url(page, query)
                if not url:
                    return []

                # Navigation vers la page des avis
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                # Attente supplémentaire pour le chargement complet
                await asyncio.sleep(5)
                
                # Attente que les avis se chargent
                try:
                    # Attente de différents sélecteurs possibles pour les avis
                    selectors = [
                        "div.post_con",
                        "div.critique_con",
                        "div.avis",
                        "div.commentaire",
                        "div.content div[class*='post']"
                    ]
                    
                    for selector in selectors:
                        try:
                            await page.wait_for_selector(selector, timeout=5000)
                            logger.info(f"Sélecteur d'avis trouvé: {selector}")
                            break
                        except:
                            continue
                            
                except Exception as e:
                    logger.warning(f"Timeout en attendant les avis: {e}")
                
                html = await page.content()
                soup = BeautifulSoup(html, "html.parser")
                
                # Sélection des avis avec différents sélecteurs
                reviews_html = []
                for selector in selectors:
                    reviews_html = soup.select(selector)
                    if reviews_html:
                        logger.info(f"Avis trouvés avec le sélecteur {selector}: {len(reviews_html)}")
                        break
                
                logger.info(f"Nombre total d'avis trouvés: {len(reviews_html)}")

                reviews = []
                for review_html in reviews_html[:10]:
                    try:
                        # Extraction des éléments de l'avis avec différents sélecteurs
                        title = (
                            review_html.select_one(".entete_critique") or
                            review_html.select_one(".titre_critique") or
                            review_html.select_one("div[class*='titre']")
                        )
                        title = title.get_text(strip=True) if title else "Avis sans titre"
                        
                        author = (
                            review_html.select_one(".entete_login") or
                            review_html.select_one(".username") or
                            review_html.select_one("div[class*='user']")
                        )
                        author = author.get_text(strip=True) if author else "Anonyme"
                        
                        date = (
                            review_html.select_one(".entete_date") or
                            review_html.select_one(".date_avis") or
                            review_html.select_one("div[class*='date']")
                        )
                        date = date.get_text(strip=True) if date else datetime.now().strftime("%d/%m/%Y")
                        
                        # Extraction de la note depuis le widget rateit
                        note = review_html.select_one(".rateit-selected")
                        rating = None
                        if note:
                            try:
                                # Extraction de la note depuis l'attribut data-rating
                                rating_element = review_html.select_one(".rateit")
                                if rating_element and "data-rating" in rating_element.attrs:
                                    rating = float(rating_element["data-rating"])
                                    logger.info(f"Note trouvée: {rating} (data-rating)")
                                else:
                                    # Fallback: comptage des étoiles
                                    stars = len(review_html.select(".rateit-selected"))
                                    if stars > 0:
                                        rating = stars
                                        logger.info(f"Note trouvée: {rating} étoiles")
                            except Exception as e:
                                logger.warning(f"Impossible de parser la note: {e}")
                        
                        content = (
                            review_html.select_one(".cri_corps_critique") or
                            review_html.select_one(".contenu") or
                            review_html.select_one("div[class*='post']") or
                            review_html.select_one("div[class*='contenu']")
                        )
                        content_text = ""
                        if content:
                            # Suppression des éléments non pertinents
                            for element in content.find_all(["span", "div", "a"]):
                                if any(cls in element.get("class", []) for cls in ["rateit", "date", "entete", "interaction", "post_items"]):
                                    element.decompose()
                            
                            # Extraction du texte
                            content_text = content.get_text(strip=True)
                            
                            # Nettoyage du texte
                            content_text = content_text.replace("Signaler ce contenu", "")
                            content_text = content_text.replace("Page de la critique", "")
                            content_text = content_text.replace("★", "")  # Suppression des étoiles
                            content_text = " ".join(content_text.split())  # Normalisation des espaces
                            
                            # Suppression des dates et des noms d'utilisateurs au début
                            lines = content_text.split("\n")
                            cleaned_lines = []
                            for line in lines:
                                # Ignorer les lignes qui contiennent des dates ou des noms d'utilisateurs
                                if not any(x in line.lower() for x in ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]):
                                    cleaned_lines.append(line)
                            
                            content_text = " ".join(cleaned_lines)
                            
                            # Suppression des étoiles et des dates du titre
                            title = title.replace("★", "")
                            title = " ".join(title.split())
                            for month in ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]:
                                if month in title.lower():
                                    title = title.split(month)[0].strip()

                        # Conversion de la note sur 5 en sentiment
                        sentiment = "positif" if rating and rating >= 4 else "négatif" if rating and rating <= 2 else "neutre"
                        confidence = abs((rating or 2.5) - 2.5) * 20 if rating else 50

                        reviews.append(Review(
                            title=title,
                            content=content_text,
                            author=author,
                            date=date,
                            rating=rating,
                            sentiment=sentiment,
                            confidence=confidence
                        ))
                    except Exception as e:
                        logger.error(f"Erreur lors du parsing d'un avis Babelio : {e}")
                        continue

                return reviews
                
            finally:
                await context.close()
                await browser.close()

class ReviewScraper:
    def __init__(self):
        self.babelio_scraper = BabelioScraper()

    async def search_reviews(self, query: str, max_results: int = 10) -> List[Review]:
        """Recherche des avis sur Babelio"""
        try:
            reviews = await self.babelio_scraper.get_reviews(query)
            # Tri par confiance et limitation du nombre de résultats
            reviews.sort(key=lambda x: x.confidence, reverse=True)
            return reviews[:max_results]
            
        except Exception as e:
            logger.error(f"Erreur lors de la recherche des avis : {str(e)}")
            return [] 