// Textes de l'interface, en français (/) et en anglais (/en/). La langue vient de <html lang>.

const list = (rows, key, name) => rows.map((row) => `${name(row.aspect)} (${row[key]})`).join(', ');
const lower = (text) => text[0].toLowerCase() + text.slice(1);
const plural = (n, word) => `${n} ${word}${n > 1 ? 's' : ''}`;
const date = (locale) => (iso) =>
  new Date(iso).toLocaleDateString(locale, { day: 'numeric', month: 'long', year: 'numeric' });

const fr = {
  lang: 'fr',
  other: { lang: 'en', name: 'English', path: '/en/' },
  intro:
    'Ce que les critiques disent d’un film, aspect par aspect. À gauche ceux qui sont contre, à droite ceux qui sont pour.',
  aspect: (name) => name,
  critic: (name) => name,
  sides: { 'défavorable': 'contre', favorable: 'pour', 'mitigé': 'partagé' },
  against: 'Contre',
  for: 'Pour',
  count: (row) =>
    [
      row.unfavorable && `${row.unfavorable} contre`,
      row.mixed && plural(row.mixed, 'mitigé'),
      row.favorable && `${row.favorable} pour`,
    ].filter(Boolean).join(', '),
  voices: ({ film, critics, reviews }) => {
    if (!film) return `${reviews} avis`;
    return critics ? `${plural(critics, 'critique')} cité${critics > 1 ? 's' : ''}` : 'Aucun critique nommé';
  },
  pastedTitle: 'Vos avis',
  nobody: (side, film) => {
    const who = film ? 'critique cité' : 'avis';
    return side === 'favorable' ? `Aucun ${who} n’est favorable.` : `Aucun ${who} n’est défavorable.`;
  },
  onAspect: (name) => `À propos de : ${lower(name)}`,
  profile: 'Un bloc par critique. Choisissez un aspect, puis un nom, pour lire la citation.',
  profilePasted: 'Un bloc par avis. Choisissez un aspect, puis un avis, pour lire la citation.',
  summary: ({ divided, praised, criticised, rows, critics, kind }) => {
    const noun = kind === 'wikipedia' ? 'critiques' : 'avis';
    if (!rows) return 'Aucun jugement vérifiable dans ce texte.';
    const parts = [];
    if (divided.length) {
      parts.push(`Divisent : ${divided.map((r) => `${lower(r.aspect)} (${r.unfavorable} contre, ${r.favorable} pour)`).join(', ')}.`);
    }
    if (praised.length) parts.push(`Appréciés par au moins deux ${noun} : ${list(praised, 'favorable', lower)}.`);
    if (criticised.length) parts.push(`Critiqués par au moins deux ${noun} : ${list(criticised, 'unfavorable', lower)}.`);
    return parts.join(' ') || `Aucun point n'est partagé par deux ${noun} : ${critics} voix, chacune sur un aspect différent.`;
  },
  tooFew: 'Pas assez de critiques nommés dans l’article pour dégager des points partagés. Il en faut au moins trois.',
  tooFewPasted: 'Pas assez de jugements reconnus pour dégager des points partagés.',
  story: { open: 'Refermer l’histoire', loading: 'Lecture de l’article…', closed: 'Lire l’histoire, sans spoiler' },
  storyBy: (story) => `Rédigé par ${story.model || 'NeutraView'} d’après l’article de Wikipédia.`,
  origin: {
    from: (section) => `D’après la section «\u00a0${section || 'critique'}\u00a0» de `,
    article: (revision) => `l’article de Wikipédia, révision ${revision}`,
    none: (model) => `Aucun jugement attribué à un critique n’y a été trouvé par ${model}.`,
    extracted: (n, model, rejected) =>
      `${plural(n, 'extrait')} proposé${n > 1 ? 's' : ''} par ${model}, ` +
      (rejected
        ? `${rejected} écarté${rejected > 1 ? 's' : ''} après vérification.`
        : 'tous retrouvés mot pour mot dans le texte.'),
    lexicon: 'Analyse par lexique français, sans modèle de langue : des jugements peuvent manquer.',
    recorded: (iso) => ` Relevé enregistré le ${date('fr')(iso)}.`,
  },
  namesakes: 'Autres films du même nom',
  reported: 'Propos rapporté par Wikipédia. ',
  readSource: 'Lire dans l’article',
  loading: {
    film: (title) => `Lecture des critiques de «\u00a0${title}\u00a0»`,
    paste: 'Lecture de vos avis',
    wish: 'Recherche de films',
  },
  unknown: (query) => `Aucun film nommé «\u00a0${query}\u00a0»`,
  near: 'Wikipédia propose ces titres proches :',
  checkSpelling: 'Vérifiez l’orthographe, ou essayez le titre original.',
  failures: {
    0: 'Serveur injoignable',
    422: 'Demande à corriger',
    429: 'Limite atteinte',
    503: 'Analyse en direct indisponible',
    504: 'Délai dépassé',
  },
  failure: 'Analyse interrompue',
  failureText: ({ status, detail }) =>
    status === 0
      ? 'Le serveur ne répond pas. Vérifiez votre connexion.'
      : detail || 'Le serveur a renvoyé une erreur.',
  recordedStill: 'Ces trois relevés enregistrés restent consultables :',
  wishes: {
    title: 'Films proposés',
    by: (wishes) => (wishes.model ? `Proposés de mémoire par ${wishes.model}, sans vérification. ` : `${wishes.justification} `),
    pick: 'Choisissez un titre pour relever ses critiques.',
  },
  footer: {
    choice:
      'Les critiques cités par Wikipédia sont choisis par ses rédacteurs. Ce relevé dit ce qu’ils ont écrit, pas ce que pense le public : il n’a donc ni pourcentage ni note.',
    method:
      'Un aspect est en gras quand au moins deux critiques vont dans le même sens. Le classement par aspect est fait par un modèle de langue, qui peut se tromper ; les citations, elles, sont comparées au texte source.',
    code: 'Code et méthode sur GitHub',
  },
  entry: {
    start: 'Point de départ',
    modes: { film: 'Un titre', paste: 'Des avis à coller', wish: 'Une envie' },
    label: {
      film: 'Titre du film, en français ou en anglais',
      paste: 'Avis à analyser, séparés par une ligne vide',
      wish: 'Ce que vous avez envie de voir',
    },
    placeholder: {
      film: 'Dune, La Haine, Titanic',
      paste: 'La musique est superbe, la fin beaucoup moins.\n\nTrop long, mais quels acteurs !',
      wish: 'Un thriller lent sur la mémoire',
    },
    submit: { film: 'Relever les critiques', paste: 'Relever les avis', wish: 'Proposer des films' },
    offline: {
      film: 'L’analyse d’un nouveau film n’est pas activée sur ce serveur. Trois relevés enregistrés sont en bas de page.',
      wish: 'Sans modèle de langue sur ce serveur, les idées se limitent à trois films.',
    },
    pasteHint: (length, max, live) =>
      `De 2 à 20 avis. ${length.toLocaleString('fr')} caractères sur ${max.toLocaleString('fr')}. ` +
      (live
        ? 'Le texte est envoyé au modèle pour l’analyse, puis oublié.'
        : 'Le texte est lu par un lexique français, sans modèle de langue, puis oublié.'),
  },
};

const ASPECTS_EN = {
  'Scénario': 'Screenplay',
  'Musique': 'Music',
  'Image et effets visuels': 'Visuals and effects',
  'Mise en scène': 'Direction',
  'Montage': 'Editing',
  'Interprétation': 'Acting',
  'Personnages': 'Characters',
  'Rythme': 'Pacing',
  'Fin': 'Ending',
  'Dialogues': 'Dialogue',
  'Explications': 'Exposition',
  'Propos': 'Themes',
  'Humour': 'Humour',
  'Émotion': 'Emotion',
  'Film dans son ensemble': 'Film as a whole',
};
const aspectEn = (name) => ASPECTS_EN[name] || name;
const lowerEn = (name) => lower(aspectEn(name));

const en = {
  lang: 'en',
  other: { lang: 'fr', name: 'Français', path: '/' },
  intro: 'What critics say about a film, one aspect at a time. Those against are on the left, those for are on the right.',
  aspect: aspectEn,
  critic: (name) => name.replace(/^Avis (\d+)$/, 'Review $1'),
  sides: { 'défavorable': 'against', favorable: 'for', 'mitigé': 'mixed' },
  against: 'Against',
  for: 'For',
  count: (row) =>
    [
      row.unfavorable && `${row.unfavorable} against`,
      row.mixed && `${row.mixed} mixed`,
      row.favorable && `${row.favorable} for`,
    ].filter(Boolean).join(', '),
  voices: ({ film, critics, reviews }) => {
    if (!film) return plural(reviews, 'review');
    return critics ? `${plural(critics, 'critic')} quoted` : 'No named critic';
  },
  pastedTitle: 'Your reviews',
  nobody: (side, film) => {
    const who = film ? 'critic quoted here' : 'review';
    return side === 'favorable' ? `No ${who} is for it.` : `No ${who} is against it.`;
  },
  onAspect: (name) => `About: ${lowerEn(name)}`,
  profile: 'One block per critic. Pick an aspect, then a name, to read the quote.',
  profilePasted: 'One block per review. Pick an aspect, then a review, to read the quote.',
  summary: ({ divided, praised, criticised, rows, critics, kind }) => {
    const noun = kind === 'wikipedia' ? 'critics' : 'reviews';
    if (!rows) return 'This text contains no judgement that could be verified.';
    const parts = [];
    if (divided.length) {
      parts.push(`Divisive: ${divided.map((r) => `${lowerEn(r.aspect)} (${r.unfavorable} against, ${r.favorable} for)`).join(', ')}.`);
    }
    if (praised.length) parts.push(`Praised by at least two ${noun}: ${list(praised, 'favorable', lowerEn)}.`);
    if (criticised.length) parts.push(`Criticised by at least two ${noun}: ${list(criticised, 'unfavorable', lowerEn)}.`);
    const voices = `${critics} ${critics > 1 ? 'voices' : 'voice'}`;
    return parts.join(' ') || `No point is shared by two ${noun}: ${voices}, each on a different aspect.`;
  },
  tooFew: 'The article does not name enough critics to find shared points. It takes at least three.',
  tooFewPasted: 'Not enough judgements were recognised to find shared points.',
  story: { open: 'Close the story', loading: 'Reading the article…', closed: 'Read the story, spoiler-free' },
  storyBy: (story) =>
    `Written by ${story.model || 'NeutraView'} from the Wikipedia article${story.translated ? ', then translated from French' : ''}.`,
  origin: {
    from: (section) => (section ? `From the “${section}” section of ` : 'From '),
    article: (revision) => `the Wikipedia article, revision ${revision}`,
    none: (model) => `${model} found no judgement attributed to a critic there.`,
    extracted: (n, model, rejected) =>
      `${plural(n, 'extract')} suggested by ${model}, ` +
      (rejected ? `${rejected} discarded after checking.` : 'all found word for word in the text.'),
    lexicon: 'Read with a French word list, without a language model: judgements may be missing.',
    recorded: (iso) => ` Recorded on ${date('en-GB')(iso)}.`,
  },
  namesakes: 'Other films with this name',
  reported: 'Reported by Wikipedia. ',
  readSource: 'Read it in the article',
  loading: {
    film: (title) => `Reading what critics said about “${title}”`,
    paste: 'Reading your reviews',
    wish: 'Looking for films',
  },
  unknown: (query) => `No film called “${query}”`,
  near: 'Wikipedia suggests these similar titles:',
  checkSpelling: 'Check the spelling, or try the original title.',
  failures: {
    0: 'Server unreachable',
    422: 'Please check your request',
    429: 'Limit reached',
    503: 'Live analysis unavailable',
    504: 'It took too long',
  },
  failure: 'Analysis interrupted',
  // L'API répond en français : la version anglaise écrit ses propres messages d'après le code.
  failureText: ({ status, retryAfter }) =>
    ({
      0: 'The server is not responding. Check your connection.',
      404: 'This article is not about a film.',
      422: 'A film title takes up to 120 characters. Pasted text takes 2 to 20 reviews separated by a blank line, 15,000 characters at most.',
      429: retryAfter
        ? `This demo limits the number of analyses. Try again in ${Math.ceil(retryAfter / 60)} min.`
        : 'This demo limits the number of analyses. Try again later.',
      502: 'Wikipedia or the language model returned an error. Try again in a moment.',
      503: 'This server has no key for the language model.',
      504: 'The analysis ran past its time limit. Try again in a moment.',
    })[status] || 'The server returned an error.',
  recordedStill: 'These three recorded readings are still available:',
  wishes: {
    title: 'Suggested films',
    by: (wishes) =>
      wishes.model
        ? `Suggested from memory by ${wishes.model}, not checked. `
        : 'Matched by French keywords against three films, without a language model. ',
    pick: 'Pick a title to see what critics said.',
  },
  footer: {
    choice:
      'Wikipedia’s editors choose which critics to quote. This page reports what those critics wrote. It does not measure public opinion, so it shows no percentage and no score.',
    method:
      'An aspect is in bold when at least two critics agree on it. A language model sorts the judgements by aspect and can get it wrong. The quotes themselves are checked against the source text.',
    code: 'Code and method on GitHub (in French)',
  },
  entry: {
    start: 'Starting point',
    modes: { film: 'A title', paste: 'Reviews to paste', wish: 'A mood' },
    label: {
      film: 'Film title, in English or French',
      paste: 'Reviews to analyse, separated by a blank line',
      wish: 'What you feel like watching',
    },
    placeholder: {
      film: 'Dune, La Haine, Titanic',
      paste: 'The music is superb, the ending much less so.\n\nToo long, but what a cast!',
      wish: 'A slow thriller about memory',
    },
    submit: { film: 'Look up the critics', paste: 'Read the reviews', wish: 'Suggest films' },
    offline: {
      film: 'This server cannot analyse a new film. Three recorded readings are at the bottom of the page.',
      wish: 'Without a language model on this server, ideas are limited to three films, described in French.',
    },
    pasteHint: (length, max, live) =>
      `2 to 20 reviews. ${length.toLocaleString('en')} of ${max.toLocaleString('en')} characters. ` +
      (live
        ? 'The text is sent to the model for analysis, then forgotten.'
        : 'The text is read with a French word list, without a language model, then forgotten.'),
  },
};

export const TEXTS = { fr, en };
export const t = TEXTS[globalThis.document?.documentElement.lang] || fr;
