import { useState } from 'react';
import { marksOf, sourceLink, splitContext } from './reading';
import { t } from './texts';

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
          {!mark.own_words && t.reported}
          <a href={sourceLink(film, mark)} target="_blank" rel="noreferrer">
            {t.readSource}
          </a>
        </p>
      )}
    </div>
  );
}

function Stroke({ mark, side, film, open, onToggle, at }) {
  const critic = t.critic(mark.critic);
  return (
    <li className={`stroke ${side}${open ? ' open' : ''}`} style={{ '--at': at }}>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={`quote-${mark.id}`}
        aria-label={`${critic}${mark.outlet ? `, ${mark.outlet}` : ''}, ${t.sides[mark.judgement]}`}
        onClick={() => onToggle(mark.id)}
      >
        <span className="line" />
        <span className="who">{critic}</span>
        <span className="outlet">{mark.outlet}</span>
      </button>
      {open && <Quote mark={mark} film={film} />}
    </li>
  );
}

function Row({ row, index, reading, open, onToggle }) {
  const { against, mixed, for: praise } = marksOf(reading, row.aspect);
  // --at : rangée du trait quand les deux côtés partagent une même grille (téléphone).
  const strokes = (marks, side, from = 0) =>
    marks.length > 0 && (
      <ul className={`side ${side}`}>
        {marks.map((mark, i) => (
          <Stroke key={mark.id} mark={mark} side={side} film={reading.film} open={open === mark.id} onToggle={onToggle} at={from + i} />
        ))}
      </ul>
    );
  return (
    <section id={`aspect-${index}`} className={`row${row.shared.length ? ' shared' : ''}`}>
      <h3>{t.aspect(row.aspect)}</h3>
      <div className="marks">
        {strokes(against, 'against')}
        {strokes(praise, 'for')}
        {strokes(mixed, 'mixed', Math.max(against.length, praise.length))}
      </div>
    </section>
  );
}

export default function Scale({ reading }) {
  const [open, setOpen] = useState(null);
  const toggle = (id) => setOpen((current) => (current === id ? null : id));
  return (
    <div className="scale">
      {reading.rows.map((row, i) => (
        <Row key={row.aspect} row={row} index={i} reading={reading} open={open} onToggle={toggle} />
      ))}
    </div>
  );
}
