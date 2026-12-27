# SPDX-License-Identifier: MPL-2.0
"""Host checks against the unmodified input tree and already shared SPARC services."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here/'private-unwind251.py'))
shared = runpy.run_path(str(here/'shared-unwind251.py'))
audit = runpy.run_path(str(here/'check-program251.py'))
frames = runpy.run_path(str(here/'check-readonly-frames251.py'))
root = Path(sys.argv[1]).resolve(strict=True)
provider = root/'runtime/standard/shared'/recipe['runtime']
assert shared['alias'] in audit['Image'](provider).defs
original = root/'runtime/standard/control'/recipe['runtime']
script = '-Wl,-T,'+str(here/'readonly-frames251.ld')
wrap = '-Wl,--wrap=_Unwind_Resume'
for rel in recipe['targets']:
    name = rel.name
    path = root/('libraries' if name == 'libsstcalendar.so' else 'native')/name
    image = audit['Image'](path)
    assert recipe['runtime'] in image.needed and 'dl_iterate_phdr' in image.refs
    sal = rel == recipe['launch']
    obj = frames['Elf'](path.read_bytes())
    _, records, writable = frames['normalized'](obj, sal)
    args = ['cc', '-mcpu=v7', '-Wl,-z,text', '@objects', original, '-lgcc_eh', '-o', 'control']
    def plan(argv):
        return list(recipe['commands'](name, argv, provider, root/'runtime/private'))
    baseline = [*args[:2], script, *args[2:]] if sal else args
    links = plan(baseline)
    assert len(links) == 2
    for cmd, mode in zip(links, ('unwind', 'shared')):
        assert cmd.count(wrap) == 1 and cmd.count(script) == int(mode == 'shared')
        assert Path(cmd[-1]) == root/'runtime/private'/mode/name
        assert [s for s in cmd[:-1] if s not in (script, wrap)] == [
            str(provider if item == original else item) for item in args[:-1]]
    for bad in ([wrap, *baseline], [original, *baseline],
                [x for x in baseline if x != original], args if sal else [script, *args]):
        try:
            plan(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    print(name, 'control text, frame records, writable bytes', obj.sec['.text'][5], records, writable)
services = root/'runtime/services'
shared['verify_services'](services, audit['Image'], audit['require'], shared['services'])
for name in shared['services']:
    old, new = [audit['Image'](services/mode/name) for mode in ('control','shared')]
    assert old.refs - new.refs <= recipe['removed']
    assert old.weak_refs - new.weak_refs <= recipe['weak']
