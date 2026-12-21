"""Resolve constructor-only UNO services through their actual merged provider."""
from pathlib import Path
import runpy
import xml.etree.ElementTree as ET

merged = runpy.run_path(str(Path(__file__).with_name('merged-deps251.py')))
require, Image, core = (merged[k] for k in ('require', 'Image', 'core'))
prefix = 'vnd.sun.star.expand:$LO_LIB_DIR/'
ns = '{http://openoffice.org/2010/uno-components}'


def resolve(program, original):
    tree = ET.fromstring(original)
    require(tree.tag == ns+'components', 'Unexpected service registry')
    exports = Image(program/core).defs
    changed = {}
    result = original
    for component in tree:
        uri = component.get('uri', '')
        name = uri.removeprefix(prefix)
        if (component.tag != ns+'component' or not uri.startswith(prefix)
                or not name.endswith('.so') or name != Path(name).name or name == core
                or component.attrib != dict(loader='com.sun.star.loader.SharedLibrary',
                                             environment='gcc3', uri=uri)):
            continue
        path = program/name
        if not path.is_file() or not merged['forwarder'](path, Image(path)):
            continue
        # Legacy factory lookup depends on the original module. Never
        # retarget only some implementations of a component.
        if not len(component) or any(i.tag != ns+'implementation' or not i.get('constructor')
                                     for i in component):
            continue
        missing = {i.get('constructor') for i in component} - exports
        require(not missing, (name, missing))
        token = ('uri="'+uri+'"').encode()
        require(result.count(token) == 1, ('ambiguous provider', name))
        component.set('uri', prefix+core)
        result = result.replace(token, ('uri="'+prefix+core+'"').encode())
        changed[name] = len(component)
    require(changed and ET.tostring(ET.fromstring(result)) == ET.tostring(tree),
            'Unexpected registration changes')
    print(len(changed), 'merged providers,', sum(changed.values()), 'direct registrations')
    return result


if __name__ == '__main__':
    # Produce the adapter inputs without a prior installed SS2 package.
    import sys
    program, output = map(Path, sys.argv[1:])
    handler = runpy.run_path(str(Path(__file__).with_name('interaction-demand251.py')))
    original = (program/'services/services.rdb').read_text(encoding='utf-8')
    data = resolve(program, handler['registry'](original).encode('utf-8'))
    with output.open('xb') as stream:
        stream.write(data)
