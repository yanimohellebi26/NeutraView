"""Lexique de jugement (français, quelques mots anglais) partagé par le classement des
avis sans note (sentiment.py) et le regroupement par aspect (shared_points.py).

Les motifs s'appliquent à un texte passé par `fold` : minuscules, sans accents,
apostrophes remplacées par des espaces, ponctuation conservée.
"""
import re
import unicodedata
from typing import Tuple

_POSITIVE = [
    # adjectifs et noms
    r"excellen\w+", r"superbe\w*", r"magnifi\w+", r"genia(l|le|les|ux)", r"formidable\w*", r"parfait\w*",
    r"merveill\w+", r"exceptionnel\w*", r"remarquabl\w+", r"brillan\w+", r"fantastique\w*", r"incroyable\w*",
    r"extraordinaire\w*", r"sublime\w*", r"impressionnan\w+", r"emouvan\w+", r"touchan\w+", r"captivan\w+",
    r"passionnan\w+", r"addicti\w+", r"maitris\w+", r"reussi\w*", r"chefs? d oeuvre", r"vertigineu\w+",
    r"original\w*", r"originaux", r"inventi\w+", r"efficace\w*", r"convaincan\w+", r"lumineu\w+", r"charman\w+",
    r"attachan\w+", r"jolie?s?", r"bons?", r"bonnes?", r"beaux?", r"belles?", r"soigne\w*", r"precis\w*", r"clairs?",
    r"claires?", r"intelligen\w+", r"unique\w*", r"colore\w*", r"justes", r"subtil\w*", r"droles?", r"pas mal",
    r"bien (realise|ecrit|joue|filme|construit|rythme|mene)\w*",
    # verbes et tournures
    r"compense\w*", r"emporte\w* l adhesion", r"porte(nt)? (le film|chaque|l ensemble)", r"reste\w* en tete",
    r"sans (jamais )?perdre", r"creent? une tension", r"fai\w+ (rire|reflechir)", r"rire et reflechir",
    # anglais
    r"masterpiece", r"brilliant\w*", r"amazing", r"great", r"stunning", r"outstanding", r"beautiful\w*", r"superb",
]

_NEGATIVE = [
    r"mauvais\w*", r"nul(le|s|les)?", r"decevan\w+", r"decu\w*", r"ennuyeu\w+", r"rate(e|s|es)?", r"desastreu\w+",
    r"horrible\w*", r"affreu\w+", r"terrible\w*", r"pitoyable\w*", r"deplorable\w*", r"insupportable\w*",
    r"ininteressan\w+", r"bacle\w*", r"incoheren\w+", r"confus\w*", r"lent(e|s|es)?", r"longueurs?", r"pretentieu\w+",
    r"froids?", r"froides?", r"mievre\w*", r"lourd\w*", r"caricatur\w+", r"carte postale", r"force(e|s|es)?",
    r"previsible\w*", r"artificiel\w*", r"facilites?", r"creu(x|se|ses)", r"plat(e|s|es)", r"cliches?", r"temps morts?",
    r"trop( de| d)?( \w+)?", r"manqu\w+", r"souffr\w+", r"essouffl\w+", r"tourne\w* en rond", r"peu d",
    r"beaucoup d explications", r"pass\w+ leur temps a", r"au lieu de", r"ne suffi\w+ pas", r"appuye\w*",
    r"boring", r"disappoint\w+", r"awful", r"confusing", r"overrated", r"weak", r"dull", r"too \w+",
]


def _compile(patterns):
    return re.compile(r"(?<!\w)(?:" + "|".join(patterns) + r")(?!\w)")


_POSITIVE_RE = _compile(_POSITIVE)
_NEGATIVE_RE = _compile(_NEGATIVE)

# Une négation dans les trois mots qui précèdent, ou juste après le verbe, inverse le jugement.
_NEGATION_BEFORE = re.compile(r"(?<!\w)(pas|sans|jamais|aucune?|ni|rien|guere|not|never|no|without)( \w+){0,2} $")
_WEAKENED = re.compile(r"(?<!\w)(peu|moins) $")
_NEGATION_AFTER = re.compile(r"^ (pas|jamais|guere)(?!\w)")
_NOT_A_NEGATION = re.compile(r"(?<!\w)(sans doute|pas seulement|not only)(?!\w)")


def fold(text: str) -> str:
    """Minuscules sans accents ; « L'œuvre » devient « l oeuvre »."""
    text = text.lower().replace("œ", "oe").replace("æ", "ae")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"['’\-]", " ", text)).strip()


def count_judgements(folded: str) -> Tuple[int, int]:
    """Nombre d'expressions (favorables, défavorables) d'un texte passé par `fold`."""
    text = _NOT_A_NEGATION.sub("", folded)
    favorable = unfavorable = 0

    def negated(match) -> bool:
        before, after = text[:match.start()], text[match.end():]
        return bool(_NEGATION_BEFORE.search(before) or _NEGATION_AFTER.search(after))

    negative_spans = []
    for match in _NEGATIVE_RE.finditer(text):
        negative_spans.append(match.span())
        if negated(match):
            favorable += 1
        else:
            unfavorable += 1
    for match in _POSITIVE_RE.finditer(text):
        # « trop parfait » a déjà été compté comme une réserve
        if any(start < match.end() and match.start() < end for start, end in negative_spans):
            continue
        if negated(match) or _WEAKENED.search(text[:match.start()]):
            unfavorable += 1
        else:
            favorable += 1
    return favorable, unfavorable
