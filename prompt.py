"""Prompt Lint: highlights what makes a prompt weak, while you write it.

Purple is ambiguous, orange is missing context, red is two instructions that fight, grey is filler you can cut.

Red and orange depend on words that can be far apart. Each trigger phrase drops an invisible marker into the
text, and a later lookup skips everything except those markers, so two of them look like neighbours at any distance.
"""
import rules
from rules import *

rules.TONE.update(purple=('#E9DBFF', '#5B21A6'), orange=('#FFDDBD', '#8A3B00'))
CHARS = ASCII + ['’', '“', '”']
ANYTHING = ''.join(CHARS)

VAGUE = '''better|nicer|nice|cool|cooler|prettier|sleek|modern|good|awesome|stuff|things|something|somehow|some way|some kind of|some sort of|etc|and so on|and stuff|or something|or whatever|whatever|a few|several|a couple|a bit|a lot of
as needed|if needed|if necessary|as appropriate|appropriate|appropriately|properly|nicely|user-friendly|user friendly|high quality|high-quality|best practices|robust|intuitive|engaging|interesting|asap|soon|reasonable|improve|optimize|optimise|enhance
make it pop|make sense|makes sense|not too|maybe|cleaner|faster|more professional|more fun|clean up|look good|looks good|feel right|feels off|looks off'''.replace('\n', '|').split('|')
NOT_VAGUE = {'better': [([], ' than')], 'faster': [([], ' than')], 'good': [([], ' morning'), ([], ' evening'), ([], ' afternoon')], 'things': [('of ', '')], 'cool': [([], ' down')]}

# Orange clears as soon as the line gives some context: a colon, a quote, code, a link, a file or a reason.
MISSING = '''fix it|fix this|fix that|the bug|this bug|the error|this error|the issue|this issue|this problem|doesn't work|doesnt work|does not work|not working|isn't working|isnt working|is broken|it's broken|its broken|it broke
same as before|like before|like last time|as discussed|like i said|as i said|the usual|you know what i mean|the other one|the last one|the thing|that thing|this file|this function|this code'''.replace('\n', '|').split('|')
MISSING_START = [f'{v} {o}' for v in 'make do change improve update rewrite summarize summarise explain translate finish redo shorten edit review check'.split() for o in ('it', 'this', 'that')]
CONTEXT = ['because', 'when i', 'when you', 'after i', 'instead of', 'expected', 'should return', 'should be', 'attached', 'line ' ]
FILES = 'js ts tsx jsx py rb go rs java kt swift c cpp h css html json yaml yml toml md sql sh txt csv pdf docx png jpg'.split()

NO = [(n, '') for n in ("don't ", 'dont ', 'do not ', 'no ', 'without ', 'never ', "don't write ", 'not ')]
# Two sides that cannot both be followed. A side can hold phrases that contain the other side's words, so NO guards them.
FIGHTS = [
    ('keep it short|keep this short|be brief|brief|briefly|concise|concisely|succinct|one sentence|a sentence|one paragraph|tldr|short answer|be quick', 'detailed|in detail|comprehensive|thorough|thoroughly|in depth|in-depth|exhaustive|explain everything|cover everything|long essay|every detail'),
    ('simple|minimal|minimalist|keep it simple|barebones', 'complex|feature-rich|every feature|all the features|maximalist|flashy|elaborate|sophisticated'),
    ('formal|professional|serious', 'casual|informal|funny|playful|silly|slang'),
    ("don't change anything|dont change anything|do not change anything|don't change the code|don't touch|do not touch|without changing|leave everything|keep everything", 'rewrite|refactor|redesign|from scratch|overhaul|start over'),
    ('no dependencies|no libraries|no library|no frameworks|no framework|no packages|without dependencies|without libraries|vanilla js|zero dependencies', 'use react|use tailwind|use lodash|use next.js|use vue|use jquery|use a library|use axios|with react|with tailwind|npm install'),
    ("don't ask|dont ask|do not ask|no questions|without asking", 'ask me|ask questions|ask clarifying|ask before|ask first|check with me'),
    ("no code|don't write code|dont write code|do not write code|don't write any code|just explain|only explain|just plan|plan only", 'implement|write the code|write code|build it|code it|ship it'),
    ('plain text|no markdown|no formatting|no bullet points|no bullets', 'bullet points|use bullets|in a table|as a table|use markdown|use headings|bullet list'),
    ("only json|json only|only return json|return only json|just the code|only the code|code only|only code|no explanation|no explanations|don't explain|do not explain", 'explain|explain your|walk me through|explanation|explanations|show your reasoning'),
    ('asap|quickly|right away|as fast as possible', "take your time|don't rush|no rush"),
    ("no tests|skip tests|skip the tests|don't write tests|do not write tests|without tests", 'write tests|add tests|with tests|full test coverage|unit tests'),
    ('one file|single file|a single file', 'multiple files|separate files|split it into files|split into files'),
    ('no emojis|no emoji|without emojis|no emojis please', 'use emojis|add emojis|with emojis|lots of emojis'),
    ("eli5|like i'm five|like i'm 5|for beginners|for a beginner|complete beginner", "for experts|for an expert|i'm an expert|advanced users|phd level"),
]
FILLER = "please|pls|plz|thanks|thank you|thanks in advance|could you|can you|would you mind|i want you to|i would like you to|i'd like you to|i need you to|take a deep breath|act as a world-class expert|world-class|you are a world-class expert|just|basically|actually|very|really|if you can|if possible".split('|')


class Prompt(Marker):
    def __init__(self, family='Prompt Lint', mono=False):
        keep, rules.ASCII = rules.ASCII, CHARS  # phones and Macs type curly quotes
        super().__init__(family, ['red', 'orange', 'purple', 'grey'], mono); rules.ASCII = keep
        self.markers, self.i = set(), 0

    def flag(self, name):
        self.draw([], name, 0); self.markers.add(name); return name

    def sets(self, phrase): return [{"'": "'’", '"': '"“”'}.get(c, c.lower() + c.upper() if c.isalpha() else c) for c in phrase]

    def drop(self, phrases, flag, unless=(), left=ALNUM_, right=ALNUM_):
        """Put an invisible flag after the first letter of each phrase."""
        self.i += 1; n = f'd{self.i}'; firsts = dict.fromkeys(self.g(c) for p in phrases for c in self.sets(p)[0]); out = []
        for p in sorted(phrases, key=len, reverse=True):
            s = self.sets(p); core = lambda act: ' '.join([cls(self.g(c) for c in s[0]) + "'" + act] + [self.any(x) for x in s[1:]]); ig = []
            if left: ig.append(f'{self.any(left)} {core("")}')
            if right: ig.append(f'{core("")} {self.any(right)}')
            for pre, post in unless: ig.append(' '.join([self.any(x) for x in self.sets(pre)] + [core('')] + [self.any(x) for x in self.sets(post)]))
            # one lookup per phrase, so an exception for one phrase cannot hide another
            self.i += 1; out.append(f'lookup d{self.i} {{\n lookupflag IgnoreMarks;\n' + (f" ignore sub {', '.join(ig)};\n" if ig else '') + f' sub {core(f" lookup {n}")};\n}} d{self.i};\n')
        self.fea += f'lookup {n} {{ #sub\n' + ''.join(f' sub {g} by {g} {flag};\n' for g in firsts) + f'}} {n};\n' + ''.join(out)

    def between(self, flags, body):
        """A lookup that sees only these flags and skips all the text between them."""
        self.i += 1; self.fea += f'lookup b{self.i} {{\n lookupflag IgnoreBaseGlyphs IgnoreLigatures UseMarkFilteringSet {cls(flags)};\n{body}}} b{self.i};\n'

    def paint(self, phrases, flag, tone):
        """Colour each phrase whose first letter carries the flag."""
        self.i += 1; firsts = list(dict.fromkeys(self.g(c) for p in phrases for c in self.sets(p)[0]))
        self.fea += f"lookup p{self.i} {{\n lookupflag UseMarkFilteringSet [{flag}];\n sub {cls(firsts)}' {flag} by {cls(f'{g}.{tone}' for g in firsts)};\n}} p{self.i};\n"
        rows = []
        for p in sorted(phrases, key=len, reverse=True):
            s = self.sets(p)
            for i in range(1, len(s)):
                b = [self.g(c) for c in s[i]]
                rows.append(f" sub {' '.join(cls(f'{self.g(c)}.{tone}' for c in x) for x in s[:i])} {cls(b)}' {' '.join(self.any(x) for x in s[i + 1:])} by {cls(f'{g}.{tone}' for g in b)};\n")
        self.i += 1; self.fea += f'lookup p{self.i} {{\n lookupflag IgnoreMarks;\n' + ''.join(rows) + f'}} p{self.i};\n'


def prompt():
    F = Prompt()
    for k, (a, b) in enumerate(FIGHTS):
        a, b = a.split('|'), b.split('|'); A, B, on = F.flag(f'fa{k}'), F.flag(f'fb{k}'), F.flag(f'on{k}')
        either = [('too ', ''), ('or ', ''), ('', ' or ')]  # "formal or informal?" is a question, not a contradiction
        F.drop(a, A, unless=[('not ', '')] + either, left=ALNUM_ + '-'); F.drop(b, B, unless=NO + either, left=ALNUM_ + '-')
        # neighbouring opposites light up, then the light spreads to every other flag of the same pair
        F.between([A, B, on], f" sub {A}' {B} by {on};\n sub {B}' {A} by {on};\n")
        F.between([A, B, on], f" sub {on} [{A} {B}]' by {on};\n"); F.between([A, B, on], f" rsub [{A} {B}]' {on} by {on};\n")
        F.paint(a + b, on, 'red')
    Q, off, E = F.flag('ask'), F.flag('answered'), F.flag('context')
    F.drop(MISSING, Q, unless=[('i ', ''), ('to ', '')]); F.drop(MISSING_START, Q, left=ANYTHING)
    F.drop([':', '"', '`', '://', '@'], E, left='', right=''); F.drop(CONTEXT, E); F.drop(['.' + x for x in FILES], E, left='')
    F.between([Q, off, E], f" sub [{E} {off}] {Q}' by {off};\n"); F.between([Q, off, E], f" rsub {Q}' [{E} {off}] by {off};\n")
    F.paint(MISSING + MISSING_START, Q, 'orange')
    word = LOW + UP
    for k in range(20, 1, -1): F.mark([['[', word] + [word + ' _-'] * k + [']']], 'orange', right=ALNUM_ + '(')
    for p in sorted(VAGUE, key=len, reverse=True): F.mark([p], 'purple', unless=NOT_VAGUE.get(p, ()))
    for p in sorted(FILLER, key=len, reverse=True): F.mark([p], 'grey')
    # word rules must look past the invisible flags
    F.fea = re.sub(r'(?m)^(lookup m\d+ \{)$', r'\1\n lookupflag IgnoreMarks;', F.fea)
    F.lines(1180, 300); F.save(F.fea)


if __name__ == '__main__': prompt(); print('built prompt')
