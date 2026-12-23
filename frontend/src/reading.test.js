import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { countLabel, firstMark, marksOf, rejectedCount, sourceLink, splitContext } from './reading.js';

const folder = new URL('./data/readings/', import.meta.url);
const recorded = readdirSync(folder).map((name) => JSON.parse(readFileSync(new URL(name, folder), 'utf8')));

test('les relevés enregistrés viennent de critiques nommés, avec source et licence', () => {
  assert.equal(recorded.length, 3);
  for (const reading of recorded) {
    assert.equal(reading.status, 'ok');
    assert.match(reading.film.revision_url, /wikipedia\.org\/w\/index\.php\?oldid=\d+$/);
    assert.match(reading.film.license, /CC BY-SA/);
    assert.ok(reading.story.general_summary);
    for (const mark of reading.marks) {
      assert.ok(mark.critic && mark.context.includes(mark.quote), mark.quote);
    }
  }
});

test('chaque point partagé a au moins deux critiques distincts', () => {
  for (const reading of recorded) {
    for (const row of reading.rows) {
      const sides = marksOf(reading, row.aspect);
      for (const side of row.shared) {
        const marks = side === 'favorable' ? sides.for : sides.against;
        assert.ok(new Set(marks.map((m) => m.critic)).size >= 2, `${reading.film.title} : ${row.aspect}`);
      }
    }
  }
});

test('tous les jugements ont une place sur l’axe', () => {
  for (const reading of recorded) {
    const placed = reading.rows.flatMap((row) => Object.values(marksOf(reading, row.aspect)).flat());
    assert.equal(placed.length, reading.marks.length);
    assert.ok(placed.some((mark) => mark.id === firstMark(reading)));
  }
});

test('décompte, contexte et lien', () => {
  assert.equal(countLabel({ favorable: 3, unfavorable: 1, mixed: 2 }), '1 contre, 2 mitigés, 3 pour');
  const mark = { context: 'Il a aimé la fin, dit-il.', quote: 'aimé la fin' };
  assert.deepEqual(splitContext(mark), ['Il a ', 'aimé la fin', ', dit-il.']);
  assert.equal(sourceLink({ revision_url: 'https://x/?oldid=1' }, { quote: 'a-b, c' }), 'https://x/?oldid=1#:~:text=a%2Db%2C%20c');
  assert.equal(sourceLink(null, mark), null);
  assert.equal(rejectedCount({ rejected: { a: 1, b: 2 } }), 3);
});
