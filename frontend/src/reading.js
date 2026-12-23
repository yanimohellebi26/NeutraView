// Fonctions pures sur un relevé (réponse de /critics ou /paste).

export const SIDES = { 'défavorable': 'contre', favorable: 'pour', 'mitigé': 'partagé' };

/** Jugements d'un aspect, rangés de part et d'autre de l'axe. */
export function marksOf(reading, aspect) {
  const own = reading.marks
    .map((mark, index) => ({ ...mark, id: index }))
    .filter((mark) => mark.aspect === aspect);
  return {
    against: own.filter((mark) => mark.judgement === 'défavorable'),
    mixed: own.filter((mark) => mark.judgement === 'mitigé'),
    for: own.filter((mark) => mark.judgement === 'favorable'),
  };
}

export function countLabel(row) {
  const parts = [];
  if (row.unfavorable) parts.push(`${row.unfavorable} contre`);
  if (row.mixed) parts.push(`${row.mixed} mitigé${row.mixed > 1 ? 's' : ''}`);
  if (row.favorable) parts.push(`${row.favorable} pour`);
  return parts.join(', ');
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

/** Jugement ouvert d'emblée, pour montrer ce qu'un trait contient. */
export function firstMark(reading) {
  const [row] = reading.rows;
  if (!row) return null;
  const { against, mixed, for: praise } = marksOf(reading, row.aspect);
  return (against[0] || praise[0] || mixed[0]).id;
}
