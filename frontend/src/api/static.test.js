// node --test : le portage JavaScript doit reproduire backend/app/demo.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createStaticApi, findFilm, recommend } from './static.js';

const read = (relative) => JSON.parse(readFileSync(new URL(relative, import.meta.url), 'utf8'));
const parity = read('./static-parity.json');
const catalog = read('../../public/demo-api/catalog.json');

test('findFilm donne le même film que Python', () => {
  for (const [query, expected] of Object.entries(parity.find_film)) {
    assert.equal(findFilm(catalog, query)?.id ?? null, expected, `requête ${JSON.stringify(query)}`);
  }
});

test('recommend donne les mêmes titres que Python', () => {
  for (const [prompt, expected] of Object.entries(parity.recommend)) {
    assert.deepEqual(recommend(catalog, prompt).recommendations.map((r) => r.title), expected, prompt);
  }
});

test('chaque point exporté est soutenu par au moins deux avis distincts', () => {
  for (const id of ['inception', 'parasite', 'amelie']) {
    const { shared_points: points } = read(`../../public/demo-api/search/${id}.json`).neutral_summary.key_points;
    assert.ok(points.length > 0, id);
    for (const point of points) {
      const quotes = point.judgement === 'favorable' ? point.favorable_quotes : point.unfavorable_quotes;
      assert.ok(new Set(quotes.map((q) => q.author)).size >= 2, `${id} : ${point.aspect} (${point.judgement})`);
    }
  }
});

test("l'API statique rejoue les réponses exportées et refuse les titres inconnus", async () => {
  const api = createStaticApi(async (name) => read(`../../public/demo-api/${name}`));
  const search = await api(`/search/${encodeURIComponent('Amélie')}`);
  assert.equal(search.film.id, 'amelie');
  assert.ok(search.neutral_summary.summary.startsWith('Les avis sont'));
  assert.equal((await api('/story/Parasite')).mode, 'demo');
  assert.equal((await api('/')).static, true);
  await assert.rejects(api('/search/Titanic'), /pas dans le catalogue/);
  const suggestions = await api('/suggestions', { method: 'POST', body: JSON.stringify({ prompt: 'satire sociale' }) });
  assert.equal(suggestions.recommendations[0].title, 'Parasite');
});
