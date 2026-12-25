# Fonts that catch mistakes

These fonts read what you type and point out problems: scam links, card typos, dates that don't exist, `{first_name}` left in an email. There's no JavaScript and no server. All of it happens inside the font file.

**[Try them in your browser](https://kbdevs.github.io/font-exploration/)**

![Inbox Sans flagging a blank name, an impossible date and two scam links](images/InboxSans.png)

## Fonts for a job

Each of these does several checks in one file.

| Font | Use it for | What it catches |
|---|---|---|
| **Inbox Sans** | Email | Scam links, blanks you forgot to fill, bad dates |
| **Shell Mono** | Terminal | Dangerous commands, `chmod` numbers, cron lines, log levels, HTTP errors |
| **Contract Sans** | Agreements | Risky clauses, unfilled blanks, bad dates |
| **Prompt Lint** | AI prompts | Vague words, missing context, instructions that contradict each other, filler |

![Shell Mono](images/ShellMono.png)

![Contract Sans](images/ContractSans.png)

### Prompt Lint

![Prompt Lint marking vague, missing and contradicting parts of prompts](images/PromptLint.png)

Purple is vague, orange is missing context, red is two instructions that contradict each other, and grey is filler you can cut. "The bug" stops being orange once you say more about it on the same line.

It uses word lists and rules, not a trained model. It knows 14 kinds of contradiction, like short against detailed, so it misses any that aren't on the list. I ran it on 6,000 real prompts from [Dolly](https://huggingface.co/datasets/databricks/databricks-dolly-15k) and [OpenAssistant](https://huggingface.co/datasets/OpenAssistant/oasst1) to look for false alarms: none went red and under 1% went orange. I tuned the rules on those same prompts, and that doesn't measure how many bad prompts it catches.

[Blake Anderson](https://x.com/blakeandersonw) suggested it and picked the first three colours.

## Fonts with a trained model inside

**Phish Sense** judges web addresses it has never seen. **Small Print** spots one-sided contract terms, even when they're reworded.

![Phish Sense](images/PhishSense.png)

![Small Print](images/SmallPrint.png)

I ran the finished fonts on examples they weren't trained on:

| | Phish Sense | Small Print |
|---|---|---|
| Bad ones flagged | 44.8% | 74.4% |
| Good ones flagged by mistake | 4.4% | 4.9% |
| Bad ones marked red | 19.3% | 51.7% |
| Good ones marked red by mistake | 0.7% | 2.0% |
| Tested on | 22,742 addresses | 1,607 sentences |

Phish Sense misses more than half of scam addresses. The first version caught 62%, but it also flagged 1 in 5 normal addresses like `api.something.com`. I only noticed when I tested it on real hostnames instead of a list of popular sites, so I retrained it to stop crying wolf.

Phish Sense learned from a bigger model. I trained a neural network with 1.7 million weights on 2.1 million domains, had it score 4.2 million, and trained the small model in the font to copy those scores. The big one catches 59.9% at 3.5% false alarms, but it's far too large for a font. Small Print learned straight from 5,531 labelled contract sentences.

Inbox Sans uses a slightly smaller copy and only shows the red warnings. It catches 17.5% of scam addresses and flags 0.7% of normal ones.

## Fonts that check one thing

| Font | What it does |
|---|---|
| **Phish Sans** | Turns the fake letters in `paypaI.com` and `rnicrosoft.com` red |
| **Check Digit** | Runs the card number checksum and shows a tick or a cross |
| **Real Date** | Red for dates that don't exist, amber for dates the US and Europe read differently |
| **Leftover Sans** | Flags `{first_name}`, `[Event]`, `undefined` and `TBD` |
| **Fine Print** | Highlights clauses like "automatically renew" |
| **Allergen Sans** | Marks common allergens in an ingredients list |
| **Tail Mono** | Colours log levels and explains HTTP status codes |
| **Cron Mono** | Labels each cron field and turns impossible values red |
| **Chmod Mono** | Shows `644` as `rw-r--r--` |
| **Fifty Mono** | Commit titles turn amber past 50 characters and red past 72 |
| **Readback Mono** | Names the characters people mix up, like O and 0 |

![Check Digit](images/CheckDigit.png)

![Cron Mono](images/CronMono.png)

## Use one

Download a file from [`fonts/`](fonts). Use the TTF for apps and the WOFF2 for websites.

```css
@font-face {
  font-family: "Inbox Sans";
  src: url("InboxSans.woff2") format("woff2");
}

textarea {
  font-family: "Inbox Sans", sans-serif;
}
```

In a code editor or terminal, turn on ligatures or contextual alternates if the colours don't show up. I've only tested these in Chromium so far.

## Make your own

Paste this to your coding agent and change the first line:

```text
Make me a font that highlights [the mistake you keep making].
Clone https://github.com/kbdevs/font-exploration and read README.md, kit.py and rules.py.
Add a font to rules.py using Marker: mark() for patterns, each() for a list of phrases.
Add its sample to site.py, and add cases to tests/check.mjs for text it should flag and text it should leave alone.
Build it, run npm test, and show me a screenshot.
```

## How it works

Fonts can swap one letter shape for another depending on the letters around it. That's how "fi" becomes a single shape in some fonts. A font can also hold coloured shapes. Put those together and you get "if these letters appear in this order, show the red ones".

- **Word and pattern rules** cover most of the fonts here.
- **Counting** needs a font to remember things. Check Digit has hidden copies of every digit, one for each position and running total, so the letter it picks is also its memory.
- **Matching words far apart** uses invisible markers. Prompt Lint drops one at each phrase it knows, then a later rule skips everything except the markers, so "short" and "in detail" look like neighbours.
- **The trained models** use the same trick. Each letter gets a learned weight based on it and the two letters before it. The font adds the weights up as you type and colours the text if the total is high enough.

The models are logistic regression, not neural networks. The weights are rounded to a few levels so they fit in the font.

## Limits

- They miss things. Don't rely on Phish Sense, Inbox Sans or Allergen Sans to keep you safe.
- They only change how text looks. Copying gives you exactly what you typed.
- A line break cuts off the context, so text that wraps can be judged in pieces.
- A green tick in Check Digit means there's no typo. It doesn't mean the card is real.
- The word lists are in English.

## Build it yourself

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python rules.py          # the rule-based fonts
./fetch_data.sh          # data for training Small Print and testing Phish Sense
python learned.py        # builds the two model fonts and prints the accuracy
python bundles.py        # Inbox Sans, Shell Mono and Contract Sans
python prompt.py         # Prompt Lint
python site.py           # the demo page
npm install && npx playwright install chromium && npm test
```

The Phish Sense weights are in `models/`. The code that trained the big network isn't in the repo yet. The domain lists change all the time, so your accuracy numbers will be slightly different.

| File | What's in it |
|---|---|
| `kit.py` | Drawing shapes, colours and saving fonts |
| `phish.py`, `rules.py` | The rule-based fonts |
| `learned.py` | Training, and turning a model into a font |
| `models/` | Trained weights for Phish Sense |
| `bundles.py` | The combined fonts. Start here to make your own mix |
| `prompt.py` | Prompt Lint |
| `tests/check.mjs` | Types 252 samples into a browser and checks the colours |

## Credits

The idea comes from [Geist Mono Highlight](https://geist-mono-highlight.vercel.app) by Shu Ding. [Slop Sans](https://x.com/michael_chomsky/status/2135554079753711864) showed that a trained model can fit in a font. [uh-oh-mono](https://github.com/megadjou/uh-oh-mono) already does dangerous commands as its own font.

The letters are from [Geist and Geist Mono](https://github.com/vercel/geist-font).

Training data:

- [Phishing.Database](https://github.com/Phishing-Database/Phishing.Database), MIT
- [HaGeZi threat feeds](https://github.com/hagezi/dns-blocklists), GPL-3.0
- Normal sites from [Tranco](https://tranco-list.eu), [Chrome UX Report](https://github.com/zakird/crux-top-lists), Cisco Umbrella and [Common Crawl](https://commoncrawl.org/web-graphs). One of Tranco's sources, Cloudflare Radar, is CC BY-NC 4.0
- UNFAIR-ToS from [LexGLUE](https://huggingface.co/datasets/coastalcph/lex_glue), CC BY 4.0

None of that data is in this repo. If you want to use Phish Sense or Inbox Sans commercially, check the terms of these lists first.

## License

The fonts are under the [SIL Open Font License 1.1](fonts/OFL.txt), same as Geist. The code is [MIT](LICENSE).
