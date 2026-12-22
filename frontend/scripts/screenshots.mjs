// Captures d'écran du parcours principal, pour le README.
// Prérequis : l'application tourne (docker compose up) et Chrome est installé.
//   npm install --no-save playwright-core
//   node scripts/screenshots.mjs [url] [dossier-de-sortie]
import { chromium } from 'playwright-core';

const url = process.argv[2] || 'http://127.0.0.1:3000';
const outDir = process.argv[3] || '../docs';

const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1100, height: 900 }, deviceScaleFactor: 1 });
page.setDefaultTimeout(8000); // échoue vite si une autre application répond à cette adresse
const errors = [];
page.on('pageerror', (err) => errors.push(err.message));
page.on('console', (msg) => msg.type() === 'error' && errors.push(msg.text()));

// Laisse retomber les effets de survol et d'ondulation (ripple) de MUI
const settle = async () => {
  await page.mouse.move(0, 0);
  await page.waitForTimeout(800);
};

await page.goto(url, { waitUntil: 'networkidle' });
await page.getByRole('button', { name: 'Inception' }).click();
await page.getByRole('heading', { name: 'Résumé neutre', exact: true }).waitFor();
// Déplie les citations du premier point critiqué, puis cadre jusqu'à la liste des avis
await page.locator('details', { hasText: '0 pour, 2 contre' }).first().locator('summary').click();
await page.evaluate(() => window.scrollTo(0, 0));
const reviews = await page.getByRole('heading', { name: /^Les \d+ avis$/ }).boundingBox();
await page.setViewportSize({ width: 1100, height: Math.ceil(reviews.y) - 8 });
await settle();
await page.screenshot({ path: `${outDir}/search-inception.png` });
await page.setViewportSize({ width: 1100, height: 900 });

await page.getByRole('tab', { name: 'Histoire' }).click();
await page.getByRole('button', { name: /Présenter l'histoire/ }).click();
await page.getByText("L'histoire, sans spoiler").waitFor();
await settle();
await page.screenshot({ path: `${outDir}/story-inception.png` });

await page.getByRole('tab', { name: 'Suggestions' }).click();
await page.getByPlaceholder(/Décrivez/).fill('une satire sociale sur les inégalités');
await page.getByRole('button', { name: 'Envoyer' }).click();
await page.getByText(/Démo : mots-clés|LLM :/).last().waitFor();
await settle();
await page.screenshot({ path: `${outDir}/suggestions.png` });

await browser.close();
if (errors.length) {
  console.error('Erreurs dans la page :\n' + errors.join('\n'));
  process.exit(1);
}
console.log(`Captures écrites dans ${outDir}`);
