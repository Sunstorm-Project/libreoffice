"""Compare the configured Hunspell sources with the Sunstorm patch on the host."""
from pathlib import Path
import runpy
import shutil
import subprocess as sp
import sys
import tempfile

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here/'hunspell251.py'))
src, fixture, corpus = (Path(p).resolve() for p in sys.argv[1:])
common = ['affentry', 'affixmgr', 'csutil', 'filemgr', 'hashmgr', 'hunspelltrace',
          'hunzip', 'phonet', 'replist', 'suggestmgr']


def instrument(code):
    prefix = '''#include <chrono>
extern int managers251, delay251, elapsed251;
std::chrono::steady_clock::time_point clock251();
'''
    start = '      mkinitcap2(scw, sunicw);\n\n      rv = checkword(u8buffer,'
    if code.count(start) != 1 or code.count('std::make_unique<SuggestMgr>') != 1:
        raise ValueError('Review test clock and constructor probes')
    code = code.replace(start, start.replace('\n\n', '\n      elapsed251 = delay251;\n'))
    code = code.replace('std::make_unique<SuggestMgr>', '(++managers251, std::make_unique<SuggestMgr>')
    code = code.replace('MAXSUGGESTION, pAMgr.get());', 'MAXSUGGESTION, pAMgr.get()));')
    return prefix + code.replace('std::chrono::steady_clock::now()', 'clock251()')


with tempfile.TemporaryDirectory() as temp:
    out = Path(temp)
    (out/'rules.aff').write_text('''SET UTF-8
KEEPCASE K
FORBIDDENWORD F
ONLYINCOMPOUND O
NEEDAFFIX N
WARN W
SFX S Y 1
SFX S 0 s .
''')
    (out/'rules.dic').write_text('''12
root/S
fixed/K
bad/F
only/O
needs/N
homonym/N
homonym
Block/F
block
über
longdictionaryentryforallocation
warning/W
''')
    (out/'flags.aff').write_text("""SET UTF-8
FLAG num
IGNORE '
COMPOUNDFLAG 9
COMPOUNDMIN 3
SFX 1 Y 1
SFX 1 0 s .
SFX 2 Y 1
SFX 2 0 x .
PFX 1 Y 1
PFX 1 0 pre .
SFX 65534 Y 1
SFX 65534 a y a
""")
    (out/'flags.dic').write_text('2\nalpha/1,9\nbeta/2,65534,9\n')
    cases = sorted(p for p in corpus.iterdir() if p.suffix in ('.good', '.wrong'))
    words = sum(len(p.read_bytes().splitlines()) for p in cases)
    if len(cases) != 252 or words != 1472:
        raise ValueError('Review Hunspell corpus coverage')
    for path in cases:
        for suffix in ('.aff', '.dic'):
            if not path.with_suffix(suffix).is_file():
                raise FileNotFoundError(path.with_suffix(suffix))
    (out/'cases').write_text(''.join(str(p)+'\n' for p in cases))
    observations = []
    results = {}
    for mode in ('baseline', 'candidate'):
        work = out/mode
        work.mkdir()
        for pattern in ('*.cxx', '*.hxx', '*.h'):
            for file in src.glob(pattern):
                shutil.copyfile(file, work/file.name)
        path = work/'hunspell.cxx'
        if mode == 'candidate':
            path = recipe['patched'](src, work)
        (work/'probe.cxx').write_text(instrument(path.read_text()))
        flags = ['c++', '-std=c++14', '-O1', '-DBUILDING_LIBHUNSPELL', '-DHAVE_CONFIG_H',
                 '-DHUNSPELL_STATIC', '-I', work, '-I', src.parents[1]]
        sp.run([*flags, *(work/(x+'.cxx') for x in common), here/'check-hunspell251.cxx',
                work/'probe.cxx', '-o', 'check'], cwd=out, check=True)
        lines = sp.check_output([out/'check', fixture/'test251.aff', fixture/'test251.dic',
                                 'rules.aff', 'rules.dic'], cwd=out, text=True).splitlines()
        results[mode] = lines
        observations.append(sp.check_output([out/'check', 'cases'], cwd=out, timeout=120))
        print(mode, *(s for s in lines if s.startswith(('cost ', 'flags ', 'query 251 Second ', 'missing ', 'stream '))), sep='\n', flush=True)

    if observations[0] != observations[1] or observations[0].count(b'\n') != words:
        raise ValueError('Different direct spelling results in the upstream corpus')
    print(len(cases), 'word lists,', words, 'spelling results, info and roots verified')

    def measure(rows):
        return {s[1]: tuple(map(int, s[2:])) for s in map(str.split, rows) if s[0] == 'cost'}

    def unchanged(rows):
        return [s for s in rows if not s.startswith(('cost ', 'query 251 ', 'rules 251 '))]

    before, after = results.values()
    if unchanged(before) != unchanged(after):
        raise ValueError('Ordinary dictionary, morphology, stream or suggestion results changed')
    for row in ('query 250 Second 1 32', 'query 251 Second 0 32', 'rules 250 Roots 1 32 root'):
        if row not in before:
            raise ValueError(('baseline not reproduced', row))
    for row in ('query 251 Second 1 32', 'query 251 Secondx 0 32', 'rules 251 Root 1 32',
                'rules 251 Roots 0 32', 'rules 251 Fixed 0 32', 'rules 251 Bad 0 34',
                'rules 251 Only 0 32', 'rules 251 Needs 0 32', 'rules 251 Homonym 1 32',
                'rules 251 Block 0 34', 'rules 251 Über 1 32', 'rules 251 Warning 1 96',
                'first 1 <second>', 'repeat 1 <second>', 'stem 1 <root>', 'managers 2',
                'flags bety 1', 'flags betax 1', 'flags alphaalpha 1', "flags a'lpha 1",
                'flags prealpha 1', 'flags alphax 0', 'split second-page 1',
                'split second-unknown 0', 'stream 60', 'missing 0 0'):
        if row not in map(str.rstrip, after):
            raise ValueError(('unexpected spelling result', row))
    a, b = map(measure, (before, after))
    phases = ('open', 'checks', 'first', 'repeat')
    if [a[p][0] for p in phases] != [1]*4 or [b[p][0] for p in phases] != [0, 0, 1, 1]:
        raise ValueError('Check suggestion manager lifetimes')
    for phase in ('open', 'checks', 'size16', 'size256', 'size2048', 'size25000'):
        if b[phase][2] >= a[phase][2]:
            raise ValueError(('no reduction in cumulative new requests', phase))
    if b['checks'][1] >= a['checks'][1] or b['repeat'] != a['repeat']:
        raise ValueError('Check spelling allocations and suggestion reuse')
    print('Deadline, dictionary flags, streams, compound checks, scaling and reuse verified')
