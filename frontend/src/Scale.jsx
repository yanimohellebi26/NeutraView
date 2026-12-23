import { useState } from 'react';
import { SIDES, countLabel, firstMark, marksOf, sourceLink, splitContext } from './reading';

function Quote({ mark, film }) {
  const [before, quote, after] = splitContext(mark);
  return (
    <div className="quote" id={`quote-${mark.id}`}>
      <blockquote lang={film?.lang}>
        {before}
        <mark>{quote}</mark>
        {after}
      </blockquote>
      {film && (
        <p>
          {!mark.own_words && 'Propos rapporté par Wikipédia. '}
          <a href={sourceLink(film, mark)} target="_blank" rel="noreferrer">
            Lire dans l’article
          </a>
        </p>
      )}
    </div>
  );
}

function Stroke({ mark, side, film, open, onToggle, order, at }) {
  return (
    <li className={`stroke ${side}${open ? ' open' : ''}`} style={{ '--order': order, '--at': at }}>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={`quote-${mark.id}`}
        aria-label={`${mark.critic}${mark.outlet ? `, ${mark.outlet}` : ''} : ${SIDES[mark.judgement]}`}
        onClick={() => onToggle(mark.id)}
      >
        <span className="line" />
        <span className="who">{mark.critic}</span>
        <span className="outlet">{mark.outlet}</span>
      </button>
      {open && <Quote mark={mark} film={film} />}
    </li>
  );
}

function Row({ row, reading, open, onToggle, start }) {
  const { against, mixed, for: praise } = marksOf(reading, row.aspect);
  // --at : rangée du trait quand les deux côtés partagent une même grille (téléphone).
  const strokes = (marks, side, from = 0) =>
    marks.length > 0 && (
      <ul className={`side ${side}`}>
        {marks.map((mark, i) => (
          <Stroke key={mark.id} mark={mark} side={side} film={reading.film} open={open === mark.id} onToggle={onToggle} order={start + i} at={from + i} />
        ))}
      </ul>
    );
  return (
    <section className={`row${row.shared.length ? ' shared' : ''}`}>
      <h3>{row.aspect}</h3>
      <p className="count">{countLabel(row)}</p>
      <div className="marks">
        {strokes(against, 'against')}
        {strokes(praise, 'for')}
        {strokes(mixed, 'mixed', Math.max(against.length, praise.length))}
      </div>
    </section>
  );
}

// Monté avec une clé par relevé : le premier trait est ouvert à chaque nouveau film.
export default function Scale({ reading }) {
  const [open, setOpen] = useState(() => firstMark(reading));
  const toggle = (id) => setOpen((current) => (current === id ? null : id));
  return (
    <div className="scale">
      <div className="ends">
        <span>Contre</span>
        <span>Pour</span>
      </div>
      {reading.rows.map((row, i) => (
        <Row key={row.aspect} row={row} reading={reading} open={open} onToggle={toggle} start={i} />
      ))}
    </div>
  );
}
