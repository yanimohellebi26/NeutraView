"""Points partagés : ce qu'au moins deux avis distincts disent du même aspect, dans le même sens.

Méthode, sans LLM et déterministe :
1. chaque phrase est découpée en propositions (« mais », virgules, « et » entre deux jugements) ;
2. une proposition est rattachée aux aspects qu'elle nomme (scénario, musique, personnages…)
   et à un jugement, favorable ou défavorable, d'après le lexique (négations comprises) ;
3. les avis sont comptés par couple (aspect, jugement) ; un couple soutenu par moins de
   deux avis distincts n'est pas un point partagé.

Une proposition sans aspect connu ou sans jugement reconnu est ignorée : la méthode
préfère manquer un point que d'en inventer un.
"""
import re
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .lexicon import count_judgements, fold
from .models import Review

MIN_REVIEWS = 2
FAVORABLE = "favorable"
UNFAVORABLE = "défavorable"

ASPECTS = {
    "Scénario": r"scenari\w+|intrigue\w*|l histoire|plot|story|screenplay",
    "Musique": r"musi(que|ques|cal|cale|caux)|bande originale|soundtrack|score",
    "Image et effets visuels": r"visuel\w*|images?|photographie|couleurs?|colore\w*|visuals?|cinematography",
    "Mise en scène": r"mise en scene|realisation|(bien|mal) (realise|filme)\w*|directing|direction",
    "Montage": r"montage|editing",
    "Interprétation": r"act(eur|rice)s?|casting|interpretation\w*|dans le role|bien joue\w*|acting|actors?|cast",
    "Personnages": r"personnages?|characters?",
    "Rythme": r"rythme\w*|longueurs?|temps morts?|pacing",
    "Fin": r"(?<!a )(?<!jusqu a )(la|une|cette) fin|denouement|dernier acte|ending",
    "Dialogues": r"dialogues?",
    "Explications": r"expli(cation|cations|quer|quent|que)",
    "Propos": r"satire\w*|messages?|propos|inegalites?|symboles?",
    "Humour": r"humour|droles?|rire|funny|humor",
    "Émotion": r"emotions?|emouvan\w+|touchan\w+|moving",
}
_ASPECT_RES = {name: re.compile(rf"(?<!\w)(?:{pattern})(?!\w)") for name, pattern in ASPECTS.items()}

_CLAUSE = re.compile(
    r"\s*[,;:()]?\s*(?<!\w)(mais|pourtant|cependant|toutefois|but|however|although)(?!\w)\s*|\s*[,;:()]+\s*"
)
_AND = re.compile(r" (?:et|and|puis) ")
# L'auteur rapporte l'opinion d'autres spectateurs : ce n'est pas la sienne.
_REPORTED = re.compile(r"(?<!\w)(certain(e?s)|d autres|some (people|viewers)|others)(?!\w)")
# La proposition a son propre sujet : elle ne poursuit pas l'aspect précédent.
_OWN_SUBJECT = re.compile(
    r"^(le|la|les|l|un|une|des|ce|c|cette|ces|cela|on|il|elle|ils|elles|je|j|tout|chaque|quelques|son|sa|ses|"
    r"nous|vous|the|a|an|it|i|this)(?!\w)"
)
_MAX_WORDS_ENUMERATION = 4


def _aspects(clause: str, people: Optional[re.Pattern]) -> Set[str]:
    found = {name for name, pattern in _ASPECT_RES.items() if pattern.search(clause)}
    if people and people.search(clause):
        found.add("Interprétation")
    return found


def _judgement(clause: str) -> Optional[str]:
    favorable, unfavorable = count_judgements(clause)
    if favorable == unfavorable:
        return None
    return FAVORABLE if favorable > unfavorable else UNFAVORABLE


def _split_and(clause: str, people: Optional[re.Pattern]) -> List[str]:
    """Coupe sur « et » si la gauche porte déjà un jugement et que la droite nomme un aspect.

    « La photo et la musique sont superbes » reste entier ; « le scénario est confus et
    les acteurs sont bons » donne deux propositions.
    """
    for match in _AND.finditer(clause):
        left, right = clause[:match.start()], clause[match.end():]
        if any(count_judgements(left)) and _aspects(right, people):
            return [left, *_split_and(right, people)]
    return [clause]


def _clauses(sentence: str, people: Optional[re.Pattern]) -> Iterable[Tuple[bool, str]]:
    """Propositions d'une phrase, avec un indicateur d'opposition (« mais »)."""
    start, contrast = 0, False
    pieces = []
    for match in _CLAUSE.finditer(sentence):
        pieces.append((contrast, sentence[start:match.start()]))
        start, contrast = match.end(), bool(match.group(1))
    pieces.append((contrast, sentence[start:]))
    for contrast, piece in pieces:
        for index, part in enumerate(_split_and(piece.strip(" .!?…"), people)):
            if part:
                yield contrast and index == 0, part


def judge_sentence(sentence: str, people: Optional[re.Pattern] = None) -> Set[Tuple[str, str]]:
    """Couples (aspect, jugement) exprimés par une phrase."""
    found: Set[Tuple[str, str]] = set()
    pending: Set[str] = set()  # aspects énumérés qui attendent leur jugement
    previous: Set[str] = set()
    for contrast, clause in _clauses(fold(sentence), people):
        if _REPORTED.search(clause):
            pending, previous = set(), set()
            continue
        if contrast:
            pending = set()
        named = _aspects(clause, people)
        targets = named | pending
        if not targets and not _OWN_SUBJECT.match(clause):
            targets = previous
        judgement = _judgement(clause)
        if judgement:
            found.update((aspect, judgement) for aspect in targets)
            pending = set()
        elif not (named and len(clause.split()) > _MAX_WORDS_ENUMERATION):
            pending = pending | named
        else:
            pending = set()
        previous = targets
    return found


def _people_pattern(people: Iterable[str]) -> Optional[re.Pattern]:
    names = [re.escape(fold(name)) for name in people if name.strip()]
    return re.compile(rf"(?<!\w)(?:{'|'.join(names)})(?!\w)") if names else None


def _reviewer_key(index: int, review: Review) -> str:
    """Un même auteur ne compte qu'une fois, même s'il publie sur deux sites."""
    author = fold(review.author)
    return author if author and author != "anonyme" else f"#{index}"


def find_shared_points(reviews: List[Review], cast: Iterable[str] = ()) -> List[Dict]:
    """Points soutenus par au moins deux avis distincts, critiques et éloges compris.

    Chaque point donne le nombre d'avis favorables et défavorables sur l'aspect, et les
    citations des deux camps. `cast` : noms des interprètes, rattachés à « Interprétation ».
    """
    people = _people_pattern(cast)
    quotes: Dict[Tuple[str, str], Dict[str, Dict]] = {}
    seen_texts: Set[str] = set()
    for index, review in enumerate(reviews):
        text = fold(review.content)
        if text in seen_texts:  # le même avis recopié sur deux sites
            continue
        seen_texts.add(text)
        key = _reviewer_key(index, review)
        for sentence in [review.title, *re.split(r"(?<=[.!?…])\s+", review.content)]:
            for pair in judge_sentence(sentence, people):
                by_review = quotes.setdefault(pair, {})
                quote = by_review.setdefault(key, {
                    "author": review.author,
                    "source": review.source,
                    "rating": review.rating,
                    "rating_scale": review.rating_scale,
                    "sentences": [],
                })
                # Un titre repris tel quel dans l'avis n'est cité qu'une fois
                quote["sentences"] = [s for s in quote["sentences"] if fold(s).strip(".!? ") not in fold(sentence)]
                quote["sentences"].append(sentence.strip())

    points = []
    for aspect in ASPECTS:
        sides = {side: list(quotes.get((aspect, side), {}).values()) for side in (FAVORABLE, UNFAVORABLE)}
        for side in (FAVORABLE, UNFAVORABLE):
            if len(sides[side]) >= MIN_REVIEWS:
                points.append({
                    "aspect": aspect,
                    "judgement": side,
                    "favorable_count": len(sides[FAVORABLE]),
                    "unfavorable_count": len(sides[UNFAVORABLE]),
                    "favorable_quotes": sides[FAVORABLE],
                    "unfavorable_quotes": sides[UNFAVORABLE],
                })
    order = list(ASPECTS)
    points.sort(key=lambda p: (
        p["judgement"] == UNFAVORABLE,
        -(p["favorable_count"] if p["judgement"] == FAVORABLE else p["unfavorable_count"]),
        order.index(p["aspect"]),
    ))
    return points
