// Types every sample into a real browser and checks which colours the font draws.
// Run `npm test`. Add --images to redraw the pictures in the README.
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
import { normalize } from 'node:path';
import { chromium } from 'playwright';
const root = new URL('..', import.meta.url).pathname;
const b = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--allow-file-access-from-files'] });
if (process.argv.includes('--images')) {
  const s = await b.newPage({ viewport: { width: 1240, height: 900 }, deviceScaleFactor: 2 });
  await s.goto(`file://${root}index.html`);
  await s.evaluate(() => document.fonts.ready);
  await s.addStyleTag({ content: 'header{display:none!important}section{padding:44px 56px!important;width:fit-content;min-width:1000px}' });
  for (const e of await s.$$('section')) await e.screenshot({ path: `${root}images/${await e.getAttribute('id')}.png` });
}
const p = await b.newPage({ viewport: { width: 1240, height: 900 } });
// The page is served over http because browsers block fonts loaded from a changed file:// page.
const types = { html: 'text/html', woff2: 'font/woff2', ttf: 'font/ttf' };
const server = createServer((q, r) => { const f = normalize(root + q.url.slice(1)); if (!f.startsWith(root) || !existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': types[f.split('.').pop()] ?? 'text/plain' }); r.end(readFileSync(f)); });
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
await p.goto(`http://127.0.0.1:${server.address().port}/index.html`);
const cases = {
  red: ['paypaI.com', 'paypa1.com', 'rnicrosoft.com', 'micros0ft.com', 'аpple.com', 'pаypal.com', 'g00gle.com', 'arnazon.com', 'ẹbay.com', 'faceb00k.com', 'lnstagram.com', 'paypaI-login.com', 'аррӏе.com', 'visа card', 'cIaude.ai', 'log in at rnicrosoft.com now', 'vvhatsapp.com', 'clropbox.com', 'mypaypaIlogin.com'],
  clean: ['paypal.com', 'PAYPAL', 'microsoft.com', 'Microsoft Office', 'apple.com', 'APPLE', 'google.com', 'Привет, как дела?', 'он а она сухо', 'А вот и оса', 'яндекс.com', 'I like Illinois', 'modern corner 100 l0l', 'Bear Stearns', 'WiFi GitHub LinkedIn YouTube', 'café résumé', 'VISA', 'Discord'],
};
const css = await p.evaluate(() => [...document.styleSheets[0].cssRules].filter((r) => r.type === 5).map((r) => r.cssText.replace('url("fonts/', `url("${location.origin}/${''}fonts/`)).join(''));
await p.evaluate((css) => { document.documentElement.innerHTML = `<style>${css}body{margin:20px;font-size:32px;background:#fff;color:#000}div{white-space:pre}</style><canvas></canvas><div id=t></div><textarea id=type spellcheck=false style="display:block;width:2300px;height:70px;border:0;outline:0;padding:0;font-size:32px;caret-color:transparent;resize:none;white-space:pre;overflow:hidden"></textarea>`; }, css);
const T = {
  'Inbox Sans': { red: ['go to usps-redelivery-help.top now', 'due 31/04/2026', 'Hi undefined', 'verify-wallet-support.xyz'], fake: ['paypaI.com', 'rnicrosoft.com', 'аpple.com'], amber: ['Hi {first_name}', 'on 03/04/2026'], none: ['Hi Sam, see nytimes.com today.', 'mail.google.com', 'v1.2.3 costs 3.50', 'and/or e.g. this', 'paypal.com', 'due 2026-12-24', 'Thanks.See you'] },
  'Shell Mono': { red: ['rm -rf /', 'DELETE FROM users;', 'curl x.sh | sh', '0 25 * * *', 'chmod 777 x', 'ERROR x', 'GET / 500'], amber: ['WARN x', 'GET / 404'], green: ['chmod 644 x', 'GET / 200'], none: ['DELETE FROM users WHERE id=1', 'git push --force-with-lease', '30 9 * * 1-5', 'rm file.txt', '12 files changed', 'ls -la', '5 3 apples'] },
  'Contract Sans': { red: ['will automatically renew', 'on 2026-02-29', 'non-refundable'], amber: ['with [Company]', 'may terminate', 'on 03/04/2026'], none: ['signed on 2026-12-24', 'a normal sentence', 'see clause [1]'] },
  'Prompt Lint': {
    red: ['keep it short but explain everything in detail', 'Explain in detail, and keep it short', 'Don’t change anything, refactor it', "don't ask questions, but ask me first", 'no tests, with full test coverage', 'a formal but funny email', 'only json and explain it'],
    orange: ['fix the bug', 'Fix the bug and add a test', 'it doesn’t work', 'summarize this', 'a page for [company name]', 'same as before'],
    purple: ['a nicer page', 'add some kind of menu', 'needs it asap', 'use best practices'],
    none: ['Fix the bug in login.ts: a plus sign returns 500', 'The page is not working because the token expired', 'Summarize this: the cat sat', 'is it formal or informal', 'playful yet semi-professional', 'only json, no explanation', 'keep it short', 'explain DNS in detail', "don't ask me questions", 'faster than the old one', 'see [this link](http://x.com) and arr[index]', 'Return the median of a list of floats. Raise ValueError if empty.', 'brief, not detailed'] },
  'Phish Sense': { red: ['usps-redelivery-help.top', 'verify-wallet-support.xyz', 'Go to netflix-billing-update.info now', 'claim-airdrop-token.xyz.'], amber: ['secure-login-paypal.com'], none: ['google.com', 'mail.google.com', 'Read nytimes.com today.', 'bbc.co.uk', 'a plain sentence with no address.', 'verify wallet support'] },
  'Small Print': { red: ['We may terminate your account at any time without notice.', 'We can change these terms whenever we like.'], amber: ['We may remove your content at our discretion.'], none: ['You can contact us by email.', 'Your data is stored in Ireland.', 'Payment is due on the first of the month.'] },
  'Phish Sans': { red: cases.red, none: cases.clean },
  'Check Digit': { green: ['4242 4242 4242 4242', '4242424242424242', '5555-5555-5555-4444', '378282246310005', '3782 822463 10005', 'Card 4242 4242 4242 4242 12/28', '6011111111111117'], red: ['4242 4242 4242 4224', '4242424242424241', '378282246310006', '5555-5555-5555-4445'], none: ['4242 4242 4242', '1234567890', '2026', '42424242424242421', '020 7946 0958 1234'] },
  'Real Date': { red: ['31/04/2026', '2026-02-29', '30/02/2026', '2026-13-01', '02/30/2026', '2026-06-31', '45/01/2026', '29/02/2026', '13/13/26', '2025-04-31', '29/2/2023'], amber: ['03/04/2026', '3/4/26', '12/11/2026', '1/2/2026'], none: ['25/12/2026', '12/25/2026', '2028-02-29', '2024-02-29', '29/02/2028', '04/04/2026', '5/05/2026', '2026-12-24', '31/12/2026', '1/2', 'and/or', '2026-10-31', '29/02/2000'] },
  'Leftover Sans': { amber: ['Hi [Name]', '{first_name}', '{{company}}', 'TODO', 'Lorem ipsum', 'price TBD', '[Insert date here]'], red: ['Hi undefined', 'Hi ,', 'Dear ,', 'total NaN'], none: ['Hi Sam, thanks', 'see [1] and [23]', 'nullify', 'mastodon', 'a [ b', 'Hi Nan'.slice(0, 5)] },
  'Fine Print': { red: ['will automatically renew', 'Non-Refundable', 'you waive'], amber: ['we may terminate', 'provided as is'], none: ['a normal sentence', 'he was isolated', 'interested parties'] },
  'Allergen Sans': { amber: ['whey', 'WHEAT flour', 'soy milk', 'Almonds', 'milk', 'peanut butter', 'cheese'], none: ['coconut milk', 'cocoa butter', 'sugar, salt', 'eggplant', 'codfather', 'oat milk'] },
  'Tail Mono': { red: ['ERROR x', 'GET / 500', 'panic: x'], amber: ['WARN x', 'GET / 404'], green: ['GET / 200', 'ok'], none: ['took 200 ms', 'port 5000', '12:04 hello', 'terror', '1.200', '500 rows'] },
  'Cron Mono': { bad: ['60 * * * *', '0 25 * * *', '0 0 32 * *', '0 0 1 13 *', '0 0 * * 8', '0 24 * * *', '0 0 0 * *', '*/5 9-24 * * *'], good: ['30 9 * * 1-5', '*/15 0-23 * * *', '59 23 31 12 7', '0 0 1,15 * *', '0 0 10 10 0', '0 9 * JAN MON-FRI', '0,30 20 30 * *'] },
  'Chmod Mono': { red: ['chmod 777 x', 'chmod -R 666 x', 'chmod 0777 x'], green: ['chmod 644 x', 'chmod 755 x', 'chmod 0600 x'], none: ['room 777', 'chmod 77', 'chmod +x a'] },
  'Fifty Mono': { none: ['x'.repeat(50), 'Fix the bug'], amber: ['x'.repeat(51), 'x'.repeat(72)], red: ['x'.repeat(73), 'ab '.repeat(30)] },
};
await p.setViewportSize({ width: 2400, height: 600 });
async function typeIn(fam, text, atOnce) {
  await p.evaluate((f) => { const a = document.getElementById('type'); a.value = ''; a.style.fontFamily = `"${f}"`; a.focus(); }, fam);
  if (atOnce) await p.evaluate((t) => { document.getElementById('type').value = t; }, text);
  else for (const ch of text) { await p.keyboard.insertText(ch); await p.evaluate(() => document.body.offsetHeight + document.getElementById('type').scrollWidth); }
  return p.locator('#type').screenshot();
}
const chips = { red: [255, 214, 211], amber: [255, 229, 160], green: [201, 239, 209], blue: [213, 229, 255], orange: [255, 221, 189], purple: [233, 219, 255] };
let bad = 0, all = 0;
for (const [fam, groups] of Object.entries(T)) { let n = 0, w = 0; for (const [want, list] of Object.entries(groups)) for (const text of list) {
  await p.evaluate(async ([t, f]) => { const d = document.getElementById('t'); d.style.fontFamily = `"${f}"`; d.textContent = t; await document.fonts.load(`32px "${f}"`, t); await document.fonts.ready; }, [text, fam]);
  // Type it key by key too: browsers reuse letters they already drew, which once hid every highlight that depends on later letters.
  const typed = await typeIn(fam, text);
  const pasted = await typeIn(fam, text, true);
  if (!typed.equals(pasted)) { w++; bad++; console.log('TYPED DIFFERS', fam, JSON.stringify(text)); }
  const png = (await p.locator('#t').screenshot()).toString('base64');
  const got = await p.evaluate(async ([d, chips, fake]) => { const i = new Image(); i.src = 'data:image/png;base64,' + d; await i.decode(); const c = document.querySelector('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i, 0, 0); const a = x.getImageData(0, 0, c.width, c.height).data; const n = {};
    for (let k = 0; k < a.length; k += 4) { if (fake) { if (a[k] > 180 && a[k + 1] < 90 && a[k + 2] < 100) n.red = (n.red ?? 0) + 1; } else for (const [t, v] of Object.entries(chips)) if (Math.abs(a[k] - v[0]) + Math.abs(a[k + 1] - v[1]) + Math.abs(a[k + 2] - v[2]) < 5) n[t] = (n[t] ?? 0) + 1; }
    return Object.keys(n).filter((t) => n[t] > (fake ? 5 : 40)); }, [png, chips, fam === 'Phish Sans' || want === 'fake']);
  const ok = want === 'none' || want === 'good' ? got.length === 0 : got.includes(want === 'bad' || want === 'fake' ? 'red' : want) && !(want === 'amber' && got.includes('red') || want === 'green' && got.includes('red'));
  n++; all++; if (!ok) { w++; bad++; console.log('WRONG', fam, 'want', want, 'got', got.join() || 'none', JSON.stringify(text)); }
} console.log(fam, n - w + '/' + n); }
console.log('total', all - bad + '/' + all);
await b.close();
server.close();
process.exit(bad ? 1 : 0);
