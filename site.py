"""Writes index.html, the demo page."""
import html

# family, what it does, sample, size in px, background, text colour
F = [
 ('Inbox Sans', 'For email. Scam links, blanks you forgot to fill and dates that do not work.', 'Hi {first_name}, your parcel is held until 31/04/2026.\nTrack it at usps-redelivery-help.top or paypaI.com\nQuestions? Visit help.nytimes.com', 40, '#FFFFFF', '#17171A'),
 ('Shell Mono', 'For the terminal. Dangerous commands, permissions, cron lines and logs.', 'rm -rf ./build && chmod 777 public\n30 25 * * 1-5\n12:05 ERROR POST /pay 502', 42, '#16181D', '#E6E8EE'),
 ('Contract Sans', 'For agreements. Risky clauses, unfilled blanks and impossible dates.', 'This agreement with [Company] will automatically renew\non 2026-02-29 and is non-refundable.', 40, '#F4F5F7', '#17171A'),
 ('Prompt Lint', 'For prompts. Purple is vague, orange is missing context, red is two instructions that fight, grey is filler.', 'Could you please fix the bug and make it look nicer\nKeep it short but explain everything in detail\nDon’t change anything, just refactor it from scratch\nFix the bug in login.ts: a plus sign in the email returns 500', 38, '#FFFFFF', '#17171A'),
 ('Phish Sense', 'A small trained model inside a font. It judges web addresses it has never seen.', 'usps-redelivery-help.top\nnetflix-billing-update.info\nmail.google.com   nytimes.com', 54, '#FFFFFF', '#17171A'),
 ('Small Print', 'A small trained model that spots one-sided contract terms, one line at a time.', 'We may terminate your account at any time without notice.\nWe can change these terms whenever we like.\nYou can contact us by email.', 38, '#F4F5F7', '#17171A'),
 ('Phish Sans', 'Turns the fake letters in a lookalike web address red.', 'paypaI.com   rnicrosoft.com\nаpple.com   paypal.com', 58, '#FFFFFF', '#17171A'),
 ('Check Digit', 'Catches a mistyped card number as you finish it.', '4242 4242 4242 4242\n4242 4242 4242 4224', 56, '#F4F5F7', '#17171A'),
 ('Real Date', 'Red dates do not exist. Amber dates mean different days in the US and Europe.', 'Due 31/04/2026 or 2026-02-29\nCall 03/04/2026, ship 25/12/2026', 48, '#FFFFFF', '#17171A'),
 ('Leftover Sans', 'Flags template text you forgot to fill in before you hit send.', 'Hi {first_name}, great to meet you at [Event].\nYour order undefined ships TBD.', 42, '#F4F5F7', '#17171A'),
 ('Fine Print', 'Highlights the contract clauses worth reading twice.', 'This plan will automatically renew and is non-refundable.\nWe may terminate it at our sole discretion.', 38, '#FFFFFF', '#17171A'),
 ('Allergen Sans', 'Marks common allergens in an ingredients list. Always read the label too.', 'Sugar, wheat flour, cocoa butter, whey powder, soy lecithin, hazelnuts, coconut milk, salt', 38, '#F4F5F7', '#17171A'),
 ('Tail Mono', 'Colours log levels and explains HTTP status codes.', '12:04 INFO  GET /home 200\n12:04 WARN  GET /api 429\n12:05 ERROR POST /pay 502', 40, '#16181D', '#E6E8EE'),
 ('Cron Mono', 'Labels each cron field and turns impossible values red.', '30 9 * * 1-5\n0 25 * * *', 64, '#FFFFFF', '#17171A'),
 ('Chmod Mono', 'Spells out permission numbers. Red means anyone can write.', 'chmod 644 notes.txt\nchmod -R 777 public', 52, '#F4F5F7', '#17171A'),
 ('Fifty Mono', 'Commit titles turn amber past 50 characters and red past 72.', 'Fix login redirect\nFix the login redirect that sent people back to the home page after signing in', 23, '#16181D', '#E6E8EE'),
 ('Readback Mono', 'Names the characters people mix up, for codes and passwords.', 'O0l1-IS5B8', 84, '#FFFFFF', '#17171A'),
]

css, body = [], []
for fam, what, text, size, bg, fg in F:
    ps = fam.replace(' ', '')
    css.append(f'@font-face{{font-family:"{fam}";src:url(fonts/{ps}.woff2) format("woff2")}}')
    lh = '1.35' if fam == 'Phish Sans' else 'normal'
    body.append(f"""<section id="{ps}" style="--bg:{bg};--fg:{fg}"><header><h2>{fam}</h2><p>{html.escape(what)}</p><a download href="fonts/{ps}.ttf">Download</a></header>
<div class="type" role="textbox" aria-multiline="true" aria-label="Type in {fam}" contenteditable="plaintext-only" spellcheck="false" autocapitalize="off" autocorrect="off" style="font-family:'{fam}';--size:{size};line-height:{lh}">{html.escape(text)}</div></section>""")
PAGE = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fonts that catch mistakes</title>
<meta name="description" content="Fonts that spot scam links, card typos and dates that do not exist as you type. No JavaScript."><link rel="canonical" href="https://kbdevs.github.io/font-exploration/">
<meta property="og:type" content="website"><meta property="og:url" content="https://kbdevs.github.io/font-exploration/"><meta property="og:title" content="Fonts that catch mistakes"><meta property="og:description" content="Fonts that spot scam links, card typos and dates that do not exist as you type. No JavaScript."><meta property="og:image" content="https://kbdevs.github.io/font-exploration/images/preview.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="An email with a blank name, an impossible date and scam links highlighted by the font">
<meta name="twitter:card" content="summary_large_image">
<style>%CSS%
*{box-sizing:border-box;margin:0}body{font:16px/1.5 system-ui,sans-serif;background:#fff;color:#17171A;-webkit-font-smoothing:antialiased}
.top{padding:64px clamp(20px,5vw,72px) 48px}h1{font-size:clamp(32px,5vw,56px);line-height:1.08;letter-spacing:-.03em;font-weight:600;text-wrap:balance;max-width:18ch}.top p{margin-top:16px;max-width:58ch;opacity:.75}
section{background:var(--bg);color:var(--fg);padding:36px clamp(20px,5vw,72px) 56px;overflow:hidden}
header{display:flex;gap:4px 20px;align-items:baseline;flex-wrap:wrap;margin-bottom:28px}h2{font-size:18px;font-weight:600}header p{flex:1;min-width:240px;opacity:.8}
a{color:inherit;text-underline-offset:3px;padding:10px 0}
.type{font-size:clamp(calc(var(--size)*.5px),calc(var(--size)*.085vw),calc(var(--size)*1px));white-space:pre-wrap;overflow-wrap:anywhere;outline:none;border-radius:8px;caret-color:var(--fg);min-height:1.4em}
.type:focus-visible{box-shadow:0 0 0 10px var(--bg),0 0 0 12px color-mix(in srgb,var(--fg) 45%,transparent)}
</style>
<div class="top"><h1>Fonts that catch mistakes</h1><p>Click any sample and change it. There is no script on this page: the fonts do all the work. They only change how text looks, and none of them is perfect, so treat them as a second pair of eyes, not a guarantee. <a href="https://github.com/kbdevs/font-exploration">Code on GitHub</a></p></div>
%BODY%</html>
'''
open('index.html', 'w').write(PAGE.replace('%CSS%', '\n'.join(css)).replace('%BODY%', '\n'.join(body)))
