"""Recherche d'un film sur Wikipédia et lecture de sa section critique (sans clé).

La section « Critical response » (anglais) ou « Accueil critique » (français) cite des
critiques nommés. Le texte est sous licence CC BY-SA 4.0 : l'API renvoie toujours le lien,
la révision lue et la licence.
"""
import asyncio
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, replace
from typing import Callable, Dict, List, Optional, Tuple

from .demo import normalize

LICENSE = "CC BY-SA 4.0"
LANGS = ("en", "fr")
MAX_SECTION_CHARS = 14000
MAX_LEAD_CHARS = 1500
MAX_PLOT_CHARS = 6000
MAX_ALTERNATIVES = 6
MAX_FETCHED = 4
MAX_RETRY_DELAY = 14
# En dessous, la section de l'autre langue est lue aussi et la plus longue est gardée.
SHORT_SECTION = 1500

# Titres de section acceptés, du plus précis au plus général.
CRITIC_HEADINGS = (
    "critical response", "critical reception", "critical reaction", "critical reactions", "critical reviews",
    "accueil critique", "réception critique", "reception critique", "critiques", "critique", "reviews",
    "critical response and legacy", "critical", "reception", "accueil", "réception", "release and reception",
    "reception and legacy", "critical analysis", "accueil et critique", "accueil du film",
)
PLOT_HEADINGS = ("plot", "synopsis", "plot summary", "premise", "résumé", "résumé détaillé")
# Sous-parties d'une section générale qui ne contiennent pas de critiques.
_NOT_CRITICS = re.compile(
    r"box.?office|accolade|award|nomination|streaming|viewership|home media|sales|legacy|audience|"
    r"distinction|récompense|entrées|public|postérité|influence|controvers|polémique", re.IGNORECASE
)


class WikipediaError(RuntimeError):
    """Wikipédia n'a pas pu être interrogée (différent de : le film n'existe pas)."""


@dataclass(frozen=True)
class FilmPage:
    title: str
    lang: str
    url: str
    revision: int
    lead: str
    section_title: str
    section: str
    plot: str = ""
    alternatives: Tuple[Dict, ...] = ()
    translation: Optional[str] = None  # titre du même article dans l'autre langue

    @property
    def name(self) -> str:
        return _SUFFIX.sub("", self.title)

    @property
    def year(self) -> Optional[int]:
        match = re.search(r"\b(?:18|19|20)\d\d\b", self.title + " " + self.lead)
        return int(match.group()) if match else None

    @property
    def revision_url(self) -> str:
        return f"https://{self.lang}.wikipedia.org/w/index.php?oldid={self.revision}"


@dataclass(frozen=True)
class NotExact:
    """Aucun film ne porte exactement ce titre ; `alternatives` peut être vide."""

    alternatives: Tuple[Dict, ...] = ()


_HEADING = re.compile(r"^(==+)\s*(.+?)\s*\1\s*$", re.MULTILINE)
# « Up (2009 film) », « Dune (film) », « Dune (film, 1984) »
_SUFFIX = re.compile(r"\s+\((?:[^()]*\s)?film(?:,[^()]*|\s\d{4})?\)$")
_FILM_LEAD = {
    "en": re.compile(
        r"\b(?:is|was) an? [^.]*?\b(?:film|movie)\b"
        r"(?! (?:series|franchise|trilogy|director|producer|maker|actor|actress|critic|composer))"
    ),
    "fr": re.compile(r"\best un [^.]*?\b(?:film|long[- ]métrage|thriller|western)\b"),
}


def split_sections(extract: str) -> Tuple[str, List[Tuple[int, str, str]]]:
    """(introduction, [(niveau, titre, texte jusqu'au prochain titre)])."""
    matches = list(_HEADING.finditer(extract))
    lead = extract[:matches[0].start()].strip() if matches else extract.strip()
    sections = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(extract)
        sections.append((len(match.group(1)), match.group(2).strip(), extract[match.end():end].strip()))
    return lead, sections


def _with_children(sections, index: int, skip: Optional[re.Pattern] = None) -> str:
    level = sections[index][0]
    parts = [sections[index][2]]
    skipped_level = None
    for child_level, title, body in sections[index + 1:]:
        if child_level <= level:
            break
        if skipped_level is not None and child_level > skipped_level:
            continue
        skipped_level = child_level if skip and skip.search(title) else None
        if skipped_level is None:
            parts.append(body)
    return "\n".join(part for part in parts if part)


def _truncate(text: str, limit: int) -> str:
    """Coupe à la fin d'un paragraphe, pour ne pas présenter une phrase tronquée."""
    if len(text) <= limit:
        return text
    cut = text.rfind("\n", 0, limit)
    return text[:cut if cut > 0 else limit]


def pick_critics_section(sections) -> Tuple[str, str]:
    """(titre, texte) de la section critique la plus précise, ou deux chaînes vides."""
    for heading in CRITIC_HEADINGS:
        for index, (_, title, _) in enumerate(sections):
            if title.lower() == heading:
                text = _with_children(sections, index, _NOT_CRITICS)
                if text:
                    return title, _truncate(text, MAX_SECTION_CHARS)
    return "", ""


def _pick_plot(sections) -> str:
    for index, (_, title, _) in enumerate(sections):
        if title.lower() in PLOT_HEADINGS:
            return _truncate(_with_children(sections, index), MAX_PLOT_CHARS)
    return ""


def _is_exact(wanted: str, article: str) -> bool:
    """Même titre, suffixe « (1984 film) » mis à part ; « Dune 1984 » convient aussi."""
    names = {normalize(article)}
    suffix = _SUFFIX.search(article)
    if suffix:
        base = article[:suffix.start()]
        year = re.search(r"\d{4}", suffix.group())
        names |= {normalize(base), normalize(f"{base} {year.group() if year else ''}")}
    return bool(wanted) and wanted in names


def rank_candidates(title: str, text_hits: List[str], prefix_hits: List[str]) -> Tuple[List[str], List[str]]:
    """(articles portant exactement ce titre, autres films possibles), dans l'ordre de la recherche."""
    wanted = normalize(title)
    # Un autre qualificatif (« (novel) », « (film series) »…) n'est pas un film.
    found = [name for name in text_hits if _SUFFIX.search(name) or not name.endswith(")")]
    found += [name for name in prefix_hits if _SUFFIX.search(name)]
    found = list(dict.fromkeys(found))
    exact = [name for name in found if _is_exact(wanted, name)]
    # L'article sans suffixe est le plus connu (« The Lion King » avant son remake) ; tri stable.
    exact.sort(key=lambda name: bool(_SUFFIX.search(name)))
    return exact, [name for name in found if name not in exact and not name.startswith(("List of", "Liste d"))]


def _open(url: str, headers: Dict) -> Dict:
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=8) as response:
        return json.load(response)


class Wikipedia:
    """`opener(url, en-têtes) -> JSON` est remplaçable dans les tests."""

    def __init__(self, contact: str = "", opener: Callable[[str, Dict], Dict] = _open):
        agent = "film-reviews-reader/1.0 (open-source demo" + (f"; {contact})" if contact else ")")
        self._headers = {"User-Agent": agent}
        self._opener = opener

    async def _get(self, lang: str, **params) -> Dict:
        query = urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, **params})
        url = f"https://{lang}.wikipedia.org/w/api.php?{query}"
        try:
            try:
                return (await asyncio.to_thread(self._opener, url, self._headers)).get("query", {})
            except urllib.error.HTTPError as exc:
                if exc.code != 429:
                    raise
                wait = float(exc.headers.get("Retry-After") or 2)
                if wait > MAX_RETRY_DELAY:
                    raise
                await asyncio.sleep(wait)  # le délai demandé, et une seule reprise
                return (await asyncio.to_thread(self._opener, url, self._headers)).get("query", {})
        except urllib.error.HTTPError as exc:
            hint = " Renseigner WIKIPEDIA_CONTACT." if exc.code == 403 else ""
            raise WikipediaError(f"Wikipédia a répondu HTTP {exc.code}.{hint}") from exc
        except (OSError, ValueError) as exc:
            raise WikipediaError(f"Wikipédia ne répond pas ({type(exc).__name__}).") from exc

    async def _candidates(self, lang: str, title: str) -> Tuple[List[str], List[str]]:
        # Deux listes en une requête : la recherche plein texte et les titres « X (… film) ».
        hits = await self._get(
            lang, list="search|prefixsearch", srsearch=f"{title} film", srlimit=6,
            pssearch=title if "(" in title else f"{title} (", pslimit=10,
        )
        exact, others = rank_candidates(
            title,
            [hit["title"] for hit in hits.get("search", [])],
            [hit["title"] for hit in hits.get("prefixsearch", [])],
        )
        # Le titre tapé peut aussi être une redirection (« Intouchables » en anglais).
        return exact if title in exact else [*exact[:MAX_FETCHED - 1], title, *exact[MAX_FETCHED - 1:]], others

    async def fetch(self, lang: str, title: str) -> Optional[FilmPage]:
        """La page, si l'article parle d'un film."""
        other = LANGS[1 - LANGS.index(lang)]
        data = await self._get(
            lang, prop="extracts|info|langlinks", explaintext=1, inprop="url", redirects=1, titles=title,
            lllang=other,
        )
        page = (data.get("pages") or [{}])[0]
        extract = page.get("extract")
        if not extract:
            return None
        lead, sections = split_sections(extract)
        if not _FILM_LEAD[lang].search(lead[:700]):
            return None
        heading, section = pick_critics_section(sections)
        links = page.get("langlinks") or []
        return FilmPage(
            title=page["title"], lang=lang, url=page.get("fullurl", ""), revision=page.get("lastrevid", 0),
            lead=lead[:MAX_LEAD_CHARS], section_title=heading, section=section, plot=_pick_plot(sections),
            translation=links[0]["title"] if links else None,
        )

    async def translated(self, page: FilmPage) -> Optional[FilmPage]:
        if not page.translation:
            return None
        return await self.fetch(LANGS[1 - LANGS.index(page.lang)], page.translation)

    async def _longest(self, page: FilmPage) -> FilmPage:
        if len(page.section) >= SHORT_SECTION:
            return page
        translated = await self.translated(page)
        return translated if translated and len(translated.section) > len(page.section) else page

    async def open(self, lang: str, title: str) -> Optional[FilmPage]:
        """Article choisi par l'utilisateur parmi les homonymes."""
        page = await self.fetch(lang, title)
        return await self._longest(page) if page else None

    async def find(self, title: str) -> "FilmPage | NotExact":
        """Le film qui porte ce titre, avec ses homonymes ; sinon, les films proches."""
        without_section, near = None, []
        for lang in LANGS:  # le français seulement si l'anglais ne donne rien
            exact, others = await self._candidates(lang, title)
            near += [{"title": name, "lang": lang} for name in others[:4]]
            for name in exact[:MAX_FETCHED]:
                page = await self.fetch(lang, name)
                if page is None:
                    continue
                # « The Matrix (1999 film) » n'est qu'une redirection vers le film déjà ouvert.
                namesakes = [n for n in exact if n not in (name, page.title) and _SUFFIX.search(n)
                             and str(page.year) not in _SUFFIX.search(n).group()]
                page = replace(await self._longest(page), alternatives=tuple(
                    {"title": n, "lang": lang} for n in namesakes[:MAX_ALTERNATIVES]))
                if page.section:
                    return page
                without_section = without_section or page
        return without_section or NotExact(tuple(near[:MAX_ALTERNATIVES]))
