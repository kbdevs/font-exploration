"""Combined fonts: several checks in one file, picked for one job."""
import sys
from kit import *
from rules import Marker, chmod, cron, danger, fineprint, leftover, phish, realdate, tail


def sense(F):
    from learned import compile_font, saved
    compile_font(saved('models/phish-small.npz'), '', F)  # coarser weights, so everything fits in one font


# family: (monospace, colours, checks in the order they get first say)
BUNDLES = {'Inbox Sans': (False, ['amber', 'red'], [leftover, realdate, phish, sense]),
           'Shell Mono': (True, ['red', 'amber', 'blue', 'green', 'grey'], [danger, chmod, cron, tail]),
           'Contract Sans': (False, ['red', 'amber'], [fineprint, leftover, realdate])}


def bundle(family):
    mono, tones, checks = BUNDLES[family]; F = Marker(family, tones, mono); save, parts = F.save, []
    F.save = parts.append  # each check hands over its rules instead of writing a file
    for check in checks: F.fea = ''; check(F)
    F.lines(1330 if mono else 1180, 300)
    save(''.join(parts))
    print('built', family, flush=True)


if __name__ == '__main__':
    for name in sys.argv[1:] or BUNDLES: bundle(name)
