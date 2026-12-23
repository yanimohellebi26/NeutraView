import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, fetchCritics, fetchStatus, fetchStory, fetchWishes, sendReviews } from './api';
import Entry from './Entry';
import Scale from './Scale';
import { rejectedCount } from './reading';
import inception from './data/readings/inception.json';
import parasite from './data/readings/parasite.json';
import amelie from './data/readings/amelie.json';

const RECORDED = [inception, parasite, amelie];
const FIRST = { kind: 'reading', reading: inception };

const longDate = (iso) => new Date(iso).toLocaleDateString('fr', { day: 'numeric', month: 'long', year: 'numeric' });
const plural = (n, word) => `${n} ${word}${n > 1 ? 's' : ''}`;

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
  const [story, setStory] = useState(null);
  const [state, setState] = useState('closed');
  const [error, setError] = useState('');
  const toggle = async () => {
    if (state === 'open') return setState('closed');
    const known = story || reading.story;
    if (known) {
      setStory(known);
      return setState('open');
    }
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
        {{ open: 'Refermer l’histoire', loading: 'Lecture de l’article…' }[state] || 'Lire l’histoire, sans spoiler'}
      </button>
      {state === 'error' && <p role="alert">{error}</p>}
      {state === 'open' && (
        <div className="prose">
          <p>{story.general_summary}</p>
          <p>{story.character_analysis}</p>
          <p>{story.additional_info}</p>
          <p className="hint">Rédigé par {story.model || 'NeutraView'} d’après l’article de Wikipédia.</p>
        </div>
      )}
    </div>
  );
}

function Origin({ reading }) {
  const { film } = reading;
  const rejected = rejectedCount(reading);
  return (
    <p className="origin">
      {film ? (
        <>
          D’après la section «&nbsp;{film.section || 'critique'}&nbsp;» de{' '}
          <a href={film.revision_url} target="_blank" rel="noreferrer">
            l’article de Wikipédia, révision {film.revision}
          </a>
          , {film.license}.{' '}
        </>
      ) : null}
      {reading.method === 'llm' && reading.extracted === 0 && `Aucun jugement attribué à un critique n’y a été trouvé par ${reading.model}.`}
      {reading.method === 'llm' && reading.extracted > 0 && (
        <>
          {plural(reading.extracted, 'extrait')} proposé{reading.extracted > 1 ? 's' : ''} par {reading.model},{' '}
          {rejected ? `${rejected} écarté${rejected > 1 ? 's' : ''} après vérification.` : 'tous retrouvés mot pour mot dans le texte.'}
        </>
      )}
      {reading.method === 'lexique' &&
        'Analyse par lexique français, sans modèle de langue : des jugements peuvent manquer.'}
      {reading.recorded && ` Relevé enregistré le ${longDate(reading.recorded)}.`}
    </p>
  );
}

function Reading({ reading, onPage }) {
  const { film } = reading;
  let voices = `${reading.reviews} avis`;
  if (film) voices = reading.critics ? `${plural(reading.critics, 'critique')} cité${reading.critics > 1 ? 's' : ''}` : 'Aucun critique nommé';
  return (
    <article>
      <header className="halves film">
        <div>
          <h2>{film ? film.title : 'Vos avis'}</h2>
          <p className="lead">
            {film?.year && `${film.year}. `}
            {voices}.
          </p>
          {film && <Story reading={reading} />}
        </div>
        <div>
          {reading.status === 'too_few' ? (
            <p className="summary">
              {film
                ? 'Pas assez de critiques nommés dans l’article pour dégager des points partagés. Il en faut au moins trois.'
                : 'Pas assez de jugements reconnus pour dégager des points partagés.'}
            </p>
          ) : (
            <p className="summary">{reading.summary}</p>
          )}
          <Origin reading={reading} />
          {reading.alternatives?.length > 0 && (
            <div className="namesakes">
              <p>Autres films du même nom</p>
              <Choices items={pageItems(reading.alternatives)} onPick={(item) => onPage(item.page)} />
            </div>
          )}
        </div>
      </header>
      {reading.rows.length > 0 && <Scale reading={reading} />}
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

const FAILURES = {
  0: 'Serveur injoignable',
  422: 'Demande à corriger',
  429: 'Limite atteinte',
  503: 'Analyse en direct indisponible',
  504: 'Délai dépassé',
};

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
    const url = new URL(window.location.href);
    url.search = new URLSearchParams({ film: title, ...(page && { page: page.title, lang: page.lang }) });
    window.history.replaceState(null, '', url);
    return run(`Lecture des critiques de «\u00a0${page?.title || title}\u00a0»`, async () => {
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

  const submit = (mode, value) => {
    if (mode === 'film') return search(value);
    if (mode === 'paste') {
      return run('Lecture de vos avis', async () => ({ kind: 'reading', reading: await sendReviews(value) }));
    }
    return run('Recherche de films', async () => ({ kind: 'wishes', wishes: await fetchWishes(value) }));
  };
  const openRecorded = (item) => {
    latest.current += 1;
    setBusy(false);
    window.history.replaceState(null, '', window.location.pathname);
    setView({ kind: 'reading', reading: item.reading });
  };

  return (
    <div className="page">
      <header className="halves masthead">
        <div>
          <h1>NeutraView</h1>
          <p>
            Ce que les critiques disent d’un film, aspect par aspect. À gauche ceux qui sont contre, à droite ceux qui
            sont pour. Chaque trait est un critique : cliquez pour lire la phrase d’où vient son jugement.
          </p>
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
          <Reading key={view.reading.film?.revision_url || view.reading.summary} reading={view.reading} onPage={(page) => search(view.reading.film.title, page)} />
        )}
        {view.kind === 'unknown' && (
          <Notice
            title={`Aucun film nommé «\u00a0${view.answer.query}\u00a0»`}
            choices={pageItems(view.answer.alternatives)}
            onPick={(item) => search(item.label, item.page)}
          >
            <p>
              {view.answer.alternatives.length
                ? 'Wikipédia propose ces titres proches :'
                : 'Vérifiez l’orthographe, ou essayez le titre original.'}
            </p>
          </Notice>
        )}
        {view.kind === 'error' && (
          <Notice title={FAILURES[view.failure.status] || 'Analyse interrompue'} choices={recordedItems} onPick={openRecorded}>
            <p>{view.failure.message}</p>
            <p>Ces trois relevés enregistrés restent consultables :</p>
          </Notice>
        )}
        {view.kind === 'wishes' && (
          <section className="halves wishes">
            <h2>Films proposés</h2>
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
                {view.wishes.model ? `Proposés de mémoire par ${view.wishes.model}, sans vérification. ` : view.wishes.justification}{' '}
                Choisissez un titre pour relever ses critiques.
              </p>
            </div>
          </section>
        )}
      </main>

      <footer className="halves">
        <div>
          <p>
            Les critiques cités par Wikipédia sont choisis par ses rédacteurs. Ce relevé dit ce qu’ils ont écrit, pas ce
            que pense le public : il n’a donc ni pourcentage ni note.
          </p>
        </div>
        <div>
          <p>
            Un aspect est en gras quand au moins deux critiques vont dans le même sens. Le classement par aspect est fait
            par un modèle de langue, qui peut se tromper ; les citations, elles, sont comparées au texte source.
          </p>
          <p>
            <a href="https://github.com/yanimohellebi26/NeutraView">Code et méthode sur GitHub</a>
          </p>
          <Choices items={recordedItems} onPick={openRecorded} />
        </div>
      </footer>
    </div>
  );
}
