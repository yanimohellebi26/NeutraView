import { useState } from 'react';
import { t } from './texts';

const MODES = ['film', 'paste', 'wish'];
const MAX_CHARS = 15000;
const { entry } = t;

function Field({ mode, live, value, onChange }) {
  const common = { id: 'entry', required: true, value, onChange, placeholder: entry.placeholder[mode] };
  return (
    <>
      <label htmlFor="entry">{entry.label[mode]}</label>
      {mode === 'paste' ? (
        <>
          <textarea {...common} rows="7" maxLength={MAX_CHARS} />
          <p className="hint">{entry.pasteHint(value.length, MAX_CHARS, live)}</p>
        </>
      ) : (
        <input {...common} autoComplete="off" maxLength={mode === 'film' ? 120 : 500} />
      )}
    </>
  );
}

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
      <div className="modes" role="group" aria-label={entry.start}>
        {MODES.map((id) => (
          <button key={id} type="button" aria-pressed={mode === id} onClick={() => setMode(id)}>
            {entry.modes[id]}
          </button>
        ))}
      </div>
      <div className={mode === 'paste' ? 'field tall' : 'field'}>
        <Field mode={mode} live={live} value={values[mode]} onChange={(e) => setValues({ ...values, [mode]: e.target.value })} />
        <button className="submit" type="submit" disabled={busy}>
          {entry.submit[mode]}
        </button>
        {!live && entry.offline[mode] && <p className="hint">{entry.offline[mode]}</p>}
      </div>
    </form>
  );
}
