"""Garde-fous de la démo publique : demandes par visiteur et par jour, cache.

Tout vit en mémoire : sur un hébergement sans serveur, chaque instance a ses compteurs.
C'est un frein à l'abus, pas une facturation exacte ; le plafond de dépense se règle chez
le fournisseur. Les relevés réussis sont aussi gardés par le CDN (en-tête Cache-Control).
"""
import time
from collections import OrderedDict, defaultdict, deque
from typing import Any, Callable, Dict, Hashable, Optional

HOUR, DAY = 3600, 86400
RETRY_SOON = 600  # un résultat incomplet n'est gardé que dix minutes


class LimitReached(RuntimeError):
    def __init__(self, message: str, retry_after: int):
        super().__init__(message)
        self.retry_after = retry_after


class CallLimiter:
    """Fenêtres glissantes. Une limite à 0 est désactivée."""

    def __init__(self, per_hour: int = 0, per_day: int = 0, clock: Callable[[], float] = time.monotonic):
        self.per_hour, self.per_day, self._clock = per_hour, per_day, clock
        self._by_visitor: Dict[str, deque] = defaultdict(deque)
        self._all: deque = deque()

    def hit(self, visitor: str) -> None:
        now = self._clock()
        for key in [k for k, calls in self._by_visitor.items() if calls[-1] <= now - HOUR]:
            del self._by_visitor[key]
        while self._all and self._all[0] <= now - DAY:
            self._all.popleft()
        if self.per_day and len(self._all) >= self.per_day:
            raise LimitReached(
                "Le nombre d'analyses prévu pour la journée est atteint.", int(self._all[0] + DAY - now) + 1)
        recent = self._by_visitor[visitor] if visitor in self._by_visitor else deque()
        while recent and recent[0] <= now - HOUR:
            recent.popleft()
        if self.per_hour and len(recent) >= self.per_hour:
            wait = int(recent[0] + HOUR - now) + 1
            raise LimitReached(
                f"Vous avez fait {self.per_hour} demandes en une heure. Réessayez dans {wait // 60 + 1} min.", wait)
        recent.append(now)
        self._by_visitor[visitor] = recent
        self._all.append(now)


class Cache:
    """Petit cache borné, à durée limitée. `put` peut raccourcir la durée d'un élément."""

    def __init__(self, size: int = 200, ttl: float = DAY, clock: Callable[[], float] = time.monotonic):
        self._size, self._ttl, self._clock = size, ttl, clock
        self._items: OrderedDict = OrderedDict()

    def get(self, key: Hashable) -> Optional[Any]:
        item = self._items.get(key)
        if item is None or self._clock() > item[0]:
            return None
        return item[1]

    def put(self, key: Hashable, value: Any, ttl: Optional[float] = None) -> None:
        self._items[key] = (self._clock() + (self._ttl if ttl is None else ttl), value)
        self._items.move_to_end(key)
        while len(self._items) > self._size:
            self._items.popitem(last=False)
