import { blocksOf, facing, reachOf, sourceLink } from './reading';
import { t } from './texts';

const LONG = 95; // caractères : au-delà, la citation est composée plus petit

function Voice({ mark, side, film }) {
  const name = side === 'favorable' ? 'for' : 'against';
  if (!mark) return <p className={`voice ${name} nobody`}>{t.nobody(side, film)}</p>;
  // Guillemets seulement si ce sont les mots du critique, et non la phrase de Wikipédia.
  const [open, close] = film?.lang === 'fr' ? ['«\u00a0', '\u00a0»'] : ['“', '”'];
  const quote = mark.quote.replace(/[.,;:\s]+$/, '');
  return (
    <figure className={`voice ${name}${quote.length > LONG ? ' long' : ''}`}>
      <blockquote lang={film?.lang}>{mark.own_words ? `${open}${quote}${close}` : quote}</blockquote>
      <figcaption>
        <strong>{t.critic(mark.critic)}</strong>
        {mark.outlet && `, ${mark.outlet}`}
        <span>
          {t.onAspect(mark.aspect)}.{' '}
          {film && !mark.own_words && t.reported}
          {film && (
            <a href={sourceLink(film, mark)} target="_blank" rel="noreferrer">
              {t.readSource}
            </a>
          )}
        </span>
      </figcaption>
    </figure>
  );
}

export function Facing({ reading }) {
  const sides = facing(reading);
  return (
    <div className="facing">
      <Voice mark={sides.against} side="défavorable" film={reading.film} />
      <Voice mark={sides.for} side="favorable" film={reading.film} />
    </div>
  );
}

/** La silhouette du film : un bloc par critique, posé du côté où il penche. */
export function Profile({ reading }) {
  return (
    <nav className="profile" style={{ '--reach': reachOf(reading.rows) }} aria-label={reading.film ? t.profile : t.profilePasted}>
      <ul>
        {reading.rows.map((row, i) => (
          <li key={row.aspect} className={row.shared.length ? 'shared' : undefined}>
            <a href={`#aspect-${i}`}>
              <span className="name">{t.aspect(row.aspect)}</span>
              <span className="blocks" aria-hidden="true">
                {blocksOf(row).map((block) => (
                  <i key={block.at} className={block.side} style={{ '--at': block.at, '--order': Math.abs(block.at) + i }} />
                ))}
              </span>
              <span className="count">{t.count(row)}</span>
            </a>
          </li>
        ))}
      </ul>
      <p className="hint">{reading.film ? t.profile : t.profilePasted}</p>
    </nav>
  );
}
