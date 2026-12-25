import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { blocksOf, facing, marksOf, reachOf, rejectedCount, sharedPoints, sourceLink, splitContext } from './reading.js';
import { TEXTS } from './texts.js';

const read = (url) => JSON.parse(readFileSync(url, 'utf8'));
const folder = new URL('./data/readings/', import.meta.url);
const recorded = readdirSync(folder).map((name) => read(new URL(name, folder)));
const evaluated = read(new URL('../../backend/evaluation/critics.json', import.meta.url)).films;
const all = [...recorded, ...evaluated].filter((reading) => reading.rows.length);
const { fr, en } = TEXTS;

test('les relevés enregistrés viennent de critiques nommés, avec source et licence', () => {
  assert.equal(recorded.length, 3);
  for (const reading of recorded) {
    assert.equal(reading.status, 'ok');
    assert.match(reading.film.revision_url, /wikipedia\.org\/w\/index\.php\?oldid=\d+$/);
    assert.match(reading.film.license, /CC BY-SA/);
    assert.ok(reading.stories.fr.general_summary && reading.stories.en.general_summary);
    for (const mark of reading.marks) {
      assert.ok(mark.critic && mark.context.includes(mark.quote), mark.quote);
    }
  }
});

test('chaque point partagé a au moins deux critiques distincts', () => {
  for (const reading of all) {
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
  for (const reading of all) {
    const placed = reading.rows.flatMap((row) => Object.values(marksOf(reading, row.aspect)).flat());
    assert.equal(placed.length, reading.marks.length);
  }
});

test('le profil a un bloc par critique, du bon côté, sans chevauchement', () => {
  assert.deepEqual(
    blocksOf({ unfavorable: 1, mixed: 1, favorable: 2 }).map(({ side, at }) => [side, at]),
    [['against', -1.5], ['mixed', -0.5], ['for', 0.5], ['for', 1.5]],
  );
  for (const { rows } of all) {
    const reach = reachOf(rows);
    for (const row of rows) {
      const blocks = blocksOf(row);
      assert.equal(blocks.length, row.unfavorable + row.mixed + row.favorable);
      assert.equal(new Set(blocks.map((b) => b.at)).size, blocks.length);
      assert.ok(blocks.every((b) => b.at >= -reach && b.at + 1 <= reach));
    }
  }
});

test('les deux citations en tête sont dans le bon camp et viennent de deux critiques', () => {
  for (const reading of all) {
    const sides = facing(reading);
    const has = (side) => reading.marks.some((mark) => mark.judgement === side);
    assert.equal(sides.against?.judgement, has('défavorable') ? 'défavorable' : undefined);
    assert.equal(sides.for?.judgement, has('favorable') ? 'favorable' : undefined);
    if (sides.against && sides.for && new Set(reading.marks.map((m) => m.critic)).size > 2) {
      assert.notEqual(sides.against.critic, sides.for.critic, reading.film.title);
    }
  }
});

test('le résumé français est celui de l’API, et tout a un nom anglais', () => {
  for (const reading of all) {
    assert.equal(fr.summary(sharedPoints(reading)), reading.summary);
    for (const row of reading.rows) assert.notEqual(en.aspect(row.aspect), undefined);
    assert.doesNotMatch(en.summary(sharedPoints(reading)), /critiques|contre|pour|ensemble|undefined/);
  }
  const source = readFileSync(new URL('../../backend/app/shared_points.py', import.meta.url), 'utf8');
  const aspects = [...source.split('ASPECTS = {')[1].split('\n}')[0].matchAll(/^ {4}"([^"]+)":/gm)].map((m) => m[1]);
  assert.ok(aspects.length > 10);
  // Un aspect sans traduction ressortirait tel quel ; seul « Humour » s'écrit pareil.
  assert.deepEqual(aspects.filter((name) => en.aspect(name) === name), ['Humour']);
});

test('les deux langues ont les mêmes textes', () => {
  const shape = (value) =>
    value && typeof value === 'object' ? Object.fromEntries(Object.keys(value).sort().map((k) => [k, shape(value[k])])) : typeof value;
  assert.deepEqual(shape(en), shape(fr));
});

test('décompte, contexte et lien', () => {
  const row = { favorable: 3, unfavorable: 1, mixed: 2 };
  assert.equal(fr.count(row), '1 contre, 2 mitigés, 3 pour');
  assert.equal(en.count(row), '1 against, 2 mixed, 3 for');
  assert.equal(en.critic('Avis 3'), 'Review 3');
  const mark = { context: 'Il a aimé la fin, dit-il.', quote: 'aimé la fin' };
  assert.deepEqual(splitContext(mark), ['Il a ', 'aimé la fin', ', dit-il.']);
  assert.equal(sourceLink({ revision_url: 'https://x/?oldid=1' }, { quote: 'a-b, c' }), 'https://x/?oldid=1#:~:text=a%2Db%2C%20c');
  assert.equal(sourceLink(null, mark), null);
  assert.equal(rejectedCount({ rejected: { a: 1, b: 2 } }), 3);
});
