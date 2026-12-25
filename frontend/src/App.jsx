import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, fetchCritics, fetchStatus, fetchStory, fetchWishes, sendReviews } from './api';
import Entry from './Entry';
import { Facing, Profile } from './Profile';
import Scale from './Scale';
import { rejectedCount, sharedPoints } from './reading';
import { t } from './texts';
import inception from './data/readings/inception.json';
import parasite from './data/readings/parasite.json';
import amelie from './data/readings/amelie.json';

const RECORDED = [inception, parasite, amelie];
const FIRST = { kind: 'reading', reading: inception };

function Choices({ items, onPick }) {
  return (
    <ul className="choices">
      {items.map((item) => (
        <li key={item.key}>
          <button type="button" onClick={() => onPick(item)}>
            {item.label}
          </button>
        </li>
      ))}
    </ul>
  );
}

const recordedItems = RECORDED.map((reading) => ({ key: reading.film.title, label: reading.film.title, reading }));
const pageItems = (alternatives) =>
  alternatives.map((page) => ({ key: `${page.lang}:${page.title}`, label: page.title, page }));

function Story({ reading }) {
  const [story, setStory] = useState(reading.stories?.[t.lang]);
  const [state, setState] = useState('closed');
  const [error, setError] = useState('');
  const toggle = async () => {
    if (state === 'open') return setState('closed');
    if (story) return setState('open');
    setState('loading');
    try {
      setStory(await fetchStory(reading.film));
      return setState('open');
    } catch (failure) {
      setError(failure.message);
      return setState('error');
    }
  };
  return (
    <div className="story">
      <button type="button" className="quiet" aria-expanded={state === 'open'} disabled={state === 'loading'} onClick={toggle}>
        {t.story[state] || t.story.closed}
      </button>
      {state === 'error' && <p role="alert">{error}</p>}
      {state === 'open' && (
        <div className="prose">
          <p>{story.general_summary}</p>
          <p>{story.character_analysis}</p>
          <p>{story.additional_info}</p>
          <p className="hint">{t.storyBy(story)}</p>
        </div>
      )}
    </div>
  );
}

function Origin({ reading }) {
  const { film, model, extracted, method, recorded } = reading;
  return (
    <p className="origin">
      {film && (
        <>
          {t.origin.from(film.section)}
          <a href={film.revision_url} target="_blank" rel="noreferrer">
            {t.origin.article(film.revision)}
          </a>
          , {film.license}.{' '}
        </>
      )}
      {method === 'llm' && (extracted ? t.origin.extracted(extracted, model, rejectedCount(reading)) : t.origin.none(model))}
      {method === 'lexique' && t.origin.lexicon}
      {recorded && t.origin.recorded(recorded)}
    </p>
  );
}

function Reading({ reading, onPage }) {
  const { film, rows } = reading;
  const title = film ? film.title : t.pastedTitle;
  const enough = reading.status === 'ok' && rows.length > 0;
  return (
    <article className="reading">
      {/* --letters : la taille du titre suit sa longueur, pour qu'il tienne la largeur comme sur une affiche. */}
      <header className="lintel" style={{ '--letters': title.length }}>
        <h2 lang={film?.lang}>{title}</h2>
        <p className="lead">
          {film?.year && `${film.year}. `}
          {t.voices(reading)}.
        </p>
      </header>
      {rows.length > 0 && (
        <div className="ends">
          <span>{t.against}</span>
          <span>{t.for}</span>
        </div>
      )}
      {enough && <Facing reading={reading} />}
      {enough && <Profile reading={reading} />}
      <div className="halves about">
        <div>
          <p className="summary">
            {reading.status === 'too_few' ? (film ? t.tooFew : t.tooFewPasted) : t.summary(sharedPoints(reading)).replaceAll(' :', '\u00a0:')}
          </p>
          {film && <Story reading={reading} />}
        </div>
        <div>
          <Origin reading={reading} />
          {reading.alternatives?.length > 0 && (
            <div className="namesakes">
              <p>{t.namesakes}</p>
              <Choices items={pageItems(reading.alternatives)} onPick={(item) => onPage(item.page)} />
            </div>
          )}
        </div>
      </div>
      {rows.length > 0 && <Scale reading={reading} />}
    </article>
  );
}

function Notice({ title, children, choices, onPick }) {
  return (
    <section className="halves notice" role="status">
      <h2>{title}</h2>
      <div>
        {children}
        {choices?.length > 0 && <Choices items={choices} onPick={onPick} />}
      </div>
    </section>
  );
}

export default function App() {
  const [view, setView] = useState(FIRST);
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState(true);
  const latest = useRef(0);
  const result = useRef(null);

  const run = useCallback(async (label, work) => {
    const ticket = ++latest.current;
    setBusy(true);
    setView({ kind: 'loading', label });
    // Sur mobile, le formulaire remplit l'écran : on amène le résultat sous les yeux.
    if (window.matchMedia('(max-width: 760px)').matches) result.current?.scrollIntoView({ block: 'start' });
    let next;
    try {
      next = await work();
    } catch (failure) {
      if (!(failure instanceof ApiError)) throw failure;
      next = { kind: 'error', failure };
    }
    if (ticket !== latest.current) return;
    setView(next);
    setBusy(false);
  }, []);

  const search = useCallback((title, page) => {
    const query = new URLSearchParams({ film: title, ...(page && { page: page.title, lang: page.lang }) });
    window.history.replaceState(null, '', `${window.location.pathname}?${query}`);
    return run(t.loading.film(page?.title || title), async () => {
      const answer = await fetchCritics(title, page);
      return answer.status === 'not_found' ? { kind: 'unknown', answer } : { kind: 'reading', reading: answer };
    });
  }, [run]);

  // Sans réponse, on ne dit rien : la demande suivante affichera l'erreur exacte.
  useEffect(() => {
    fetchStatus().then((status) => setLive(status.live !== false), () => {});
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const film = params.get('film');
    const page = params.get('page');
    if (film) search(film, page ? { title: page, lang: params.get('lang') === 'fr' ? 'fr' : 'en' } : undefined);
  }, [search]);

  const leaveFilm = () => window.history.replaceState(null, '', window.location.pathname);
  const submit = (mode, value) => {
    if (mode === 'film') return search(value);
    leaveFilm();
    if (mode === 'paste') {
      return run(t.loading.paste, async () => ({ kind: 'reading', reading: await sendReviews(value) }));
    }
    return run(t.loading.wish, async () => ({ kind: 'wishes', wishes: await fetchWishes(value) }));
  };
  const openRecorded = (item) => {
    latest.current += 1;
    setBusy(false);
    leaveFilm();
    setView({ kind: 'reading', reading: item.reading });
    result.current?.scrollIntoView({ block: 'start' });
  };

  return (
    <div className="page">
      <header className="halves masthead">
        <div>
          <div className="brand">
            <h1>NeutraView</h1>
            <a href={t.other.path + window.location.search} hrefLang={t.other.lang} lang={t.other.lang}>
              {t.other.name}
            </a>
          </div>
          <p>{t.intro}</p>
        </div>
        <Entry busy={busy} live={live} onSubmit={submit} />
      </header>

      <main ref={result} aria-busy={busy}>
        {view.kind === 'loading' && (
          <div className="waiting" role="status">
            <span className="needle" />
            <p>{view.label}</p>
          </div>
        )}
        {view.kind === 'reading' && (
          <Reading
            key={view.reading.film?.revision_url || JSON.stringify(view.reading.marks)}
            reading={view.reading}
            onPage={(page) => search(view.reading.film.title, page)}
          />
        )}
        {view.kind === 'unknown' && (
          <Notice
            title={t.unknown(view.answer.query)}
            choices={pageItems(view.answer.alternatives)}
            onPick={(item) => search(item.label, item.page)}
          >
            <p>{view.answer.alternatives.length ? t.near : t.checkSpelling}</p>
          </Notice>
        )}
        {view.kind === 'error' && (
          <Notice title={t.failures[view.failure.status] || t.failure} choices={recordedItems} onPick={openRecorded}>
            <p>{view.failure.message}</p>
            <p>{t.recordedStill}</p>
          </Notice>
        )}
        {view.kind === 'wishes' && (
          <section className="halves wishes">
            <h2>{t.wishes.title}</h2>
            <div>
              <p>{view.wishes.analysis}</p>
              <ul>
                {view.wishes.recommendations.map((film) => (
                  <li key={film.title + film.year}>
                    <button type="button" onClick={() => search(film.title)}>
                      {film.title}
                    </button>
                    <span className="year">{film.year}</span>
                    <p>{film.description}</p>
                  </li>
                ))}
              </ul>
              <p className="hint">
                {t.wishes.by(view.wishes)}
                {t.wishes.pick}
              </p>
            </div>
          </section>
        )}
      </main>

      <footer className="halves">
        <div>
          <p>{t.footer.choice}</p>
        </div>
        <div>
          <p>{t.footer.method}</p>
          <p>
            <a href="https://github.com/yanimohellebi26/NeutraView">{t.footer.code}</a>
          </p>
          <Choices items={recordedItems} onPick={openRecorded} />
        </div>
      </footer>
    </div>
  );
}
