// Fonctions pures sur un relevé (réponse de /critics ou /paste).

const withIds = (reading) => reading.marks.map((mark, index) => ({ ...mark, id: index }));

/** Jugements d'un aspect, rangés de part et d'autre de l'axe. */
export function marksOf(reading, aspect) {
  const own = withIds(reading).filter((mark) => mark.aspect === aspect);
  return {
    against: own.filter((mark) => mark.judgement === 'défavorable'),
    mixed: own.filter((mark) => mark.judgement === 'mitigé'),
    for: own.filter((mark) => mark.judgement === 'favorable'),
  };
}

/** Points partagés, prêts à être mis en phrases dans une langue ou l'autre. */
export function sharedPoints(reading) {
  const { rows } = reading;
  const only = (side) => rows.filter((row) => row.shared.length === 1 && row.shared[0] === side);
  return {
    divided: rows.filter((row) => row.shared.length === 2),
    praised: only('favorable'),
    criticised: only('défavorable'),
    rows: rows.length,
    critics: reading.critics,
    kind: reading.kind,
  };
}

/**
 * Blocs du profil d'un aspect, un par critique, en unités depuis l'axe.
 * Les mitigés sont à cheval sur l'axe et repoussent les deux camps d'autant.
 */
export function blocksOf(row) {
  const half = row.mixed / 2;
  const run = (n, side, start) => Array.from({ length: n }, (_, i) => ({ side, at: start(i) }));
  return [
    ...run(row.unfavorable, 'against', (i) => -half - i - 1),
    ...run(row.mixed, 'mixed', (i) => i - half),
    ...run(row.favorable, 'for', (i) => half + i),
  ];
}

/** Longueur, en critiques, du plus long côté de tous les aspects : l'échelle commune du profil. */
export function reachOf(rows) {
  return Math.max(...rows.map((row) => row.mixed / 2 + Math.max(row.favorable, row.unfavorable)));
}

const COMFORTABLE = 12; // mots : assez pour comprendre, assez peu pour être lu en grand
const wordCount = (mark) => mark.quote.split(/\s+/).length;
const byLegibility = (a, b) =>
  b.own_words - a.own_words || Math.abs(wordCount(a) - COMFORTABLE) - Math.abs(wordCount(b) - COMFORTABLE);

/**
 * Deux citations qui se répondent : sur le même aspect si possible, de deux critiques différents,
 * et dans les mots du critique plutôt que dans ceux de Wikipédia. Un camp vide donne null.
 */
export function facing(reading) {
  const pair = (marks) => {
    const against = marks.filter((mark) => mark.judgement === 'défavorable').sort(byLegibility)[0] || null;
    const praise = marks.filter((mark) => mark.judgement === 'favorable').sort(byLegibility);
    return { against, for: praise.find((mark) => mark.critic !== against?.critic) || praise[0] || null };
  };
  const marks = withIds(reading);
  const ownWords = (sides) => sides.against.own_words + sides.for.own_words;
  const divided = reading.rows
    .filter((row) => row.favorable && row.unfavorable)
    .map((row) => pair(marks.filter((mark) => mark.aspect === row.aspect)))
    .sort((a, b) => ownWords(b) - ownWords(a));
  return divided[0] || pair(marks);
}

/** Phrase source découpée autour de l'extrait vérifié : [avant, extrait, après]. */
export function splitContext(mark) {
  const at = mark.context.indexOf(mark.quote);
  if (at < 0) return ['', mark.quote, ''];
  return [mark.context.slice(0, at), mark.quote, mark.context.slice(at + mark.quote.length)];
}

/** Lien vers la révision lue, calé sur l'extrait dans les navigateurs qui le permettent. */
export function sourceLink(film, mark) {
  if (!film) return null;
  const fragment = encodeURIComponent(mark.quote).replace(/-/g, '%2D');
  return `${film.revision_url}#:~:text=${fragment}`;
}

export function rejectedCount(reading) {
  return Object.values(reading.rejected).reduce((sum, n) => sum + n, 0);
}
