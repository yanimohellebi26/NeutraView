import { useState } from 'react';

const MODES = [
  ['film', 'Un titre'],
  ['paste', 'Des avis à coller'],
  ['wish', 'Une envie'],
];
const MAX_CHARS = 15000;

const OFFLINE = {
  film: 'L’analyse d’un nouveau film n’est pas activée sur ce serveur. Trois relevés enregistrés sont en bas de page.',
  wish: 'Sans modèle de langue sur ce serveur, les idées se limitent à trois films.',
};

function Field({ mode, live, value, onChange }) {
  if (mode === 'paste') {
    return (
      <>
        <label htmlFor="entry">Avis à analyser, séparés par une ligne vide</label>
        <textarea
          id="entry" rows="7" required maxLength={MAX_CHARS} value={value} onChange={onChange}
          placeholder={'La musique est superbe, la fin beaucoup moins.\n\nTrop long, mais quels acteurs !'}
        />
        <p className="hint">
          De 2 à 20 avis. {value.length.toLocaleString('fr')} caractères sur {MAX_CHARS.toLocaleString('fr')}.{' '}
          {live
            ? 'Le texte est envoyé au modèle pour l’analyse, puis oublié.'
            : 'Le texte est lu par un lexique français, sans modèle de langue, puis oublié.'}
        </p>
      </>
    );
  }
  return (
    <>
      <label htmlFor="entry">{mode === 'film' ? 'Titre du film, en français ou en anglais' : 'Ce que vous avez envie de voir'}</label>
      <input
        id="entry" required autoComplete="off" maxLength={mode === 'film' ? 120 : 500} value={value} onChange={onChange}
        placeholder={mode === 'film' ? 'Dune, La Haine, Titanic' : 'Un thriller lent sur la mémoire'}
      />
    </>
  );
}

const SUBMIT = { film: 'Relever les critiques', paste: 'Relever les avis', wish: 'Proposer des films' };

export default function Entry({ busy, live, onSubmit }) {
  const [mode, setMode] = useState('film');
  const [values, setValues] = useState({ film: '', paste: '', wish: '' });
  const submit = (event) => {
    event.preventDefault();
    const value = values[mode].trim();
    if (value) onSubmit(mode, value);
  };
  return (
    <form className="entry" onSubmit={submit}>
      <div className="modes" role="group" aria-label="Point de départ">
        {MODES.map(([id, name]) => (
          <button key={id} type="button" aria-pressed={mode === id} onClick={() => setMode(id)}>
            {name}
          </button>
        ))}
      </div>
      <div className={mode === 'paste' ? 'field tall' : 'field'}>
        <Field mode={mode} live={live} value={values[mode]} onChange={(e) => setValues({ ...values, [mode]: e.target.value })} />
        <button className="submit" type="submit" disabled={busy}>
          {SUBMIT[mode]}
        </button>
        {!live && OFFLINE[mode] && <p className="hint">{OFFLINE[mode]}</p>}
      </div>
    </form>
  );
}
