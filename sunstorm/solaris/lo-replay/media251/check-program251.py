"""Check SPARC loader inputs from program headers, including stripped DSOs."""
from hashlib import sha256
from pathlib import Path
import argparse
import struct
import xml.etree.ElementTree as ET


def require(ok, why):
    if not ok:
        raise ValueError(why)


class Image:
    def __init__(self, path):
        data = path.read_bytes()
        require(data[:6] == b'\x7fELF\x01\x02' and
                struct.unpack_from('>HH', data, 16) in ((3, 2), (2, 2)), path)
        offset, = struct.unpack_from('>I', data, 28)
        width, count = struct.unpack_from('>HH', data, 42)
        require(width == 32, path)
        headers = list(struct.iter_unpack('>8I', data[offset:offset+width*count]))
        dynamic, = [h for h in headers if h[0] == 2]

        def at(address, size):
            for typ, pos, va, _, length, *_ in headers:
                if typ == 1 and va <= address and address + size <= va + length:
                    start = pos + address - va
                    require(start + size <= len(data), path)
                    return data[start:start+size]
            raise ValueError((path, address, size))

        tags = {}
        for kind, value in struct.iter_unpack('>II', at(dynamic[2], dynamic[4])):
            if not kind:
                break
            tags.setdefault(kind, []).append(value)
        strings = at(tags[5][0], tags[10][0])

        def name(pos):
            return strings[pos:strings.index(0, pos)].decode('ascii')

        require(len(tags.get(14, [])) <= 1, path)
        self.soname = name(tags[14][0]) if 14 in tags else None
        self.needed = {name(pos) for pos in tags.get(1, [])}
        self.defs, self.refs, self.weak_refs = set(), set(), set()
        require(tags[11] == [16], path)
        _, n = struct.unpack('>II', at(tags[4][0], 8))
        for key, _, _, info, other, section in struct.iter_unpack('>IIIBBH', at(tags[6][0], n*16)):
            if not key or info >> 4 not in (1, 2, 10):
                continue
            if section and (other & 3) not in (1, 2):
                self.defs.add(name(key))
            elif not section and info >> 4 != 2:
                self.refs.add(name(key))
            elif not section:
                self.weak_refs.add(name(key))


def manifest(root):
    files = {}
    for line in (root/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        rel = Path(name)
        require(not rel.is_absolute() and '..' not in rel.parts and rel not in files, name)
        f = root/'tree'/rel
        require(f.is_file() and not f.is_symlink() and sha256(f.read_bytes()).hexdigest() == digest, rel)
        files[rel] = (digest, f.stat().st_mode & 0o7777)
    require(set(files) == {p.relative_to(root/'tree') for p in (root/'tree').rglob('*')
                         if p.is_file() or p.is_symlink()}, 'package inventory')
    return files


def check(stage, sdk):
    program = stage/'libreoffice/program'
    paths = {f.name: f for f in program.iterdir()
             if f.is_file() and ('.so' in f.name or f.name == 'soffice.bin')}
    paths['libuno_sal.so.3'] = stage/'pipewake/libuno_sal.so.3'
    helper = 'font-cache251'
    if (stage/helper).is_file():
        require((stage/'font-setup251.sh').is_file() and
                b'<cachedir>/var/lo37-fc</cachedir>' in (stage/'fonts.conf').read_bytes(),
                'Incomplete native font setup')
        paths[helper] = stage/helper
    required = {'soffice.bin', 'libsofficeapp.so', 'libswlo.so', 'libsclo.so',
                'libsdlo.so', 'libvclplug_genlo.so', 'libswuilo.so', 'libpackage2.so',
                'libconfigmgrlo.so', 'libfilterconfiglo.so', 'libuno_cppuhelpergcc3.so.3'}
    suite = set(paths)
    require(required <= suite, sorted(required - suite))
    images = {}
    pending = list(suite)
    while pending:
        n = pending.pop()
        if n in images:
            continue
        if n not in paths:
            require(Path(n).name == n, n)
            paths[n] = next((d/n for d in sdk if (d/n).is_file()), None)
            require(paths[n], 'Missing dependency '+n)
        images[n] = Image(paths[n])
        pending.extend(images[n].needed)

    def closure(roots):
        todo = list(roots)
        scope = set()
        while todo:
            n = todo.pop()
            if n not in scope:
                scope.add(n)
                todo.extend(images[n].needed)
        return scope

    rules = 'libsstfontrules.so'
    font = 'libfontconfig-lo.so.1.16.1'
    if rules in suite or (font in suite and b'fontdirs251 installed' in paths[font].read_bytes()):
        require(rules in suite and font in suite and images[rules].defs == {'sst_font_rules_v1'}
                and images[rules].needed == {'libc.so.1','libsolcompat.so.1'}
                and not any(rules in image.needed for image in images.values()),
                'missing or eager font rules parser')
        require({'mmap64','munmap','dlopen','dlsym','dlclose'} <= images[font].refs
                and all(key in paths[font].read_bytes() for key in
                        (rules.encode(), b'sst_font_rules_v1', b'fontdirs251 installed', b'fontmap251 %s')),
                'wrong font cache or rules consumer')
    provider = 'libsstpngwrite.so'
    require(provider in suite and images[provider].defs == {'sunstorm_png_write_v1'},
            'Wrong PNG provider')
    require(not any(provider in x.needed for x in images.values()), 'Eager PNG provider')
    for lib, entry in [('libicglo.so', 'sunstorm_cgm_v1'),
                       ('libtextconversiondlgslo.so', 'sunstorm_chinese_v1'),
                       ('libcurl.so.4', 'curl_easy_init')]:
        require(lib in suite and entry in images[lib].defs, 'Missing '+entry)
        eager = sorted(n for n, image in images.items() if lib in image.needed)
        require(not eager, (lib, eager))
    bridge = 'lo_curl.so.4'
    signing = 'libsstsign.so'
    require(signing in suite and {'sst_sign_v1', 'sst_verify_v1'} <= images[signing].defs,
            'Missing document signature API')
    require({bridge, 'libsmime3.so'} <= images[signing].needed,
            'Missing signature transfer bridge or S/MIME')
    require(not any(signing in image.needed for image in images.values()),
            'Direct signature dependency')
    exports = {s for s in images[bridge].defs if s.startswith('curl_')}
    require(exports and exports <= images['libcurl.so.4'].defs, 'Invalid transfer API')
    initial = closure(['soffice.bin', 'libsofficeapp.so'])
    require(initial.isdisjoint({'libswlo.so', 'libsclo.so', 'libsdlo.so'}),
            'Application module loaded by startup dependency')
    language = 'libsstlanguage.so'
    i18n = 'libicui18n.so.78'
    require(language in suite and images[language].defs == {'sst_language_v1'},
            'Wrong language operations provider')
    require(i18n in images[language].needed, 'Missing ICU internationalization backend')
    require(not any(language in image.needed for image in images.values()),
            'Direct language operations dependency')
    # Writer still links the full break iterator implementation in i18npool.
    lightweight = initial | closure(['libbootstraplo.so', 'libsclo.so', 'libsdlo.so',
                                     'libvclplug_genlo.so'])
    require(i18n not in lightweight, 'Early ICU internationalization dependency')
    registry = {'libreglo.so', 'libstorelo.so'}
    readers = {'libsstidl.so': 'sst_idl_v1', 'libsstlegacy.so': 'sst_legacy_v1'}
    require(registry | readers.keys() | {'libbootstraplo.so', 'libunoidllo.so'} <= suite,
            'Incomplete registry providers')
    ordinary = initial | closure(['libbootstraplo.so', 'libswlo.so', 'libsclo.so',
                                  'libsdlo.so', 'libvclplug_genlo.so'])
    import runpy
    if 'libsstlocaleus.so' in suite:
        locales = runpy.run_path(str(Path(__file__).with_name('locale-demand251.py')))
        providers = set(locales['providers'])
        require(providers<=suite and ordinary.isdisjoint(providers),'eager or missing locale data')
        for name in suite-providers:
            require(images[name].needed.isdisjoint(providers),('direct locale dependency',name))
    tables = runpy.run_path(str(Path(__file__).with_name('locale-tables251.py')))['libraries']()
    for name, entry in tables.items():
        require(name in suite and images[name].defs == {entry}, ('Wrong table ABI', name))
        require(not any(name in image.needed for image in images.values()), ('Eager data', name))
    # Verify the imports now accessed through osl::Module instead of the PLT.
    backend = runpy.run_path(str(Path(__file__).with_name('nss-demand251.py')))['imports']
    stack = set(backend) | {'libnssutil3.so', 'libplc4.so', 'libplds4.so'}
    require(stack <= suite, ('Incomplete NSS stack', stack - suite))
    require(ordinary.isdisjoint(stack), ('Eager NSS libraries', ordinary & stack))
    formats = closure(['libooxlo.so', 'libscfiltlo.so', 'libsstpptin.so', 'libsstpptout.so'])
    unwanted = formats & (stack | {'libsmime3.so'})
    require(not unwanted, ('Eager filter NSS libraries', unwanted))
    for lib, functions in backend.items():
        missing = set(functions) - images[lib].defs
        require(not missing, ('Missing NSS functions', lib, missing))
    require(ordinary.isdisjoint({bridge, signing, 'libsmime3.so'}),
            ('Eager signature dependencies', ordinary & {bridge, signing, 'libsmime3.so'}))
    require(ordinary.isdisjoint(registry | readers.keys()), 'Eager registry provider')
    require('initRegistry_Api' in images['libreglo.so'].defs, 'Missing registry API')
    for lib, symbol in readers.items():
        require(symbol in images[lib].defs, 'Missing '+symbol)
        require('libunoidllo.so' in images[lib].needed, 'Missing type manager for '+lib)
    require(registry <= closure(['libsstlegacy.so']), 'Incomplete legacy registry')
    require(closure(['libsstidl.so']).isdisjoint(registry), 'Source reader loads old registry')
    ms = 'libmsfilterlo.so'
    require(ms in suite and 'sunstorm_reqif_v1' in images[ms].defs, 'Missing ReqIF provider')
    require(ms not in initial | closure(['libswlo.so', 'libswuilo.so']), 'Eager Writer MS filter')
    ppt = {'libsstpptin.so': {'sst_ppt_import_v1'},
           'libsstpptout.so': {'sst_ppt_export_v1', 'sst_pptx_export_v1', 'sst_ppt_preserve_v1'}}
    draw = 'libsdlo.so'
    require({'libooxlo.so', ms, *ppt}.isdisjoint(initial | closure([draw, 'libvclplug_genlo.so'])),
            'Eager Draw MS filter')
    require('_ZN15SvxMSDffManager11ReadObjTextER8SvStreamP9SdrObject' in images[ms].defs,
            'Missing shape import')
    for lib, entries in ppt.items():
        require(lib in suite and entries == images[lib].defs, 'Wrong filter ABI '+lib)
        require({draw, ms, 'libooxlo.so'} <= images[lib].needed, 'Missing filter dependency '+lib)
        require(closure([lib]) & ppt.keys() == {lib}, 'Coupled PowerPoint filters')
    math, reader, oox = 'libsmlo.so', 'libsstmathread.so', 'libooxlo.so'
    require({math, reader, oox} <= suite, 'Incomplete embedded formula installation')
    require({reader, oox, ms}.isdisjoint(ordinary | closure([math])), 'Eager formula filter')
    require(images[reader].defs == {'sst_math_read_v1'} and oox in images[reader].needed,
            'Invalid formula import provider')
    require('_ZN8msfilter7rtfutil9OutStringESt17basic_string_viewIDsSt11char_traitsIDsEEtb'
            in images[ms].defs, 'Missing RTF formula converter')
    for variant in ('C1', 'C2'):
        ctor = '_ZN3oox19FormulaImExportBase'+variant+'Ev'
        require(ctor in images[math].defs and ctor not in images[oox].defs,
                'Formula constructor ownership changed')
    security = 'libxmlsecurity.so'
    signature_libs = {security, 'libxsec_xmlsec.so'}
    operations = 'libsstxmlops.so'
    if operations in suite or b'sst_xml_operations_v1\0' in paths[security].read_bytes():
        ops = runpy.run_path(str(Path(__file__).with_name('xml-operations251.py')))
        require({operations, ops['backend']} <= suite and
                images[operations].defs == {'sst_xml_operations_v1'} and
                ops['backend'] in images[operations].needed and
                ops['calls'] <= images[operations].refs & images[ops['backend']].defs,
                'Incomplete XML operations provider')
        require(not any(operations in image.needed for image in images.values()) and
                not closure([security]) & (stack | ops['omit'] | {operations}) and
                not ops['calls'] & (images[security].refs | images[security].defs),
                'XML operations loaded eagerly or interposed')
    require(signature_libs <= suite and signature_libs.isdisjoint(initial | closure(['libsdlo.so'])),
            'Missing or eager signature service')
    services = ET.parse(program/'services/services.rdb').getroot()
    if ('libsstnodes.so' in suite or
            any(c.get('uri', '').endswith('/libsstnodes.so') for c in services)):
        rdf = runpy.run_path(str(Path(__file__).with_name('rdf-nodes251.py')))
        rdf['verify'](paths, images, closure, services, require)
    handler = 'libsstinteraction.so'
    registered = [(component.get('uri', '').split('/')[-1], impl.get('constructor'))
                  for component in services for impl in component
                  if impl.get('name') == 'com.sun.star.comp.uui.UUIInteractionHandler']
    if handler in suite or any(name == handler for name, _ in registered):
        entry = 'sst_interaction_handler_v1'
        provider = 'libuuilo.so'
        require({handler, provider} <= suite and registered == [(handler, entry)],
                'Incomplete UUI registration')
        require(images[handler].defs == {entry} and
                'com_sun_star_comp_uui_UUIInteractionHandler_get_implementation' in images[provider].defs,
                'UUI constructor unavailable')
        require(provider not in closure([handler]) and not {handler, provider} & ordinary,
                'Eager UUI dialog dependency')
    math_services = {impl.get('constructor') for component in services
                     if component.get('uri', '').endswith('/'+math) for impl in component}
    require({'Math_FormulaDocument_get_implementation', 'Math_XMLImporter_get_implementation',
             'Math_XMLExporter_get_implementation'} <= math_services <= images[math].defs,
            'Missing native formula service')
    entry = 'css_comp_Impress_oox_PowerPointExport'
    require(entry in images[draw].defs and any(
        impl.get('constructor') == entry and impl.get('name') == 'com.sun.star.comp.Impress.oox.PowerPointExport'
        for component in services if component.get('uri', '').endswith('/'+draw)
        for impl in component), 'Missing PowerPoint export constructor')
    registrations = {impl.get('name'): impl.get('constructor') for component in services
                     if component.get('uri', '').endswith('/'+security) for impl in component}
    for service in ('CertificateContainer', 'DocumentDigitalSignatures'):
        constructor = registrations.get('com.sun.star.security.'+service)
        require(constructor in images[security].defs, 'Missing signature constructor '+service)
    parser = 'liborcus-parser-0.21.so.0'
    require(parser in suite and 'sunstorm_csv_v1' in images[parser].defs, 'Missing CSV provider')
    require('libcuilo.so' in suite and 'libscfiltlo.so' in suite, 'Incomplete Calc installation')
    require(parser not in initial | closure(['libsclo.so', 'libcuilo.so']), 'Eager CSV parser')
    require(parser in closure(['libscfiltlo.so']), 'Missing spreadsheet parser linkage')
    require('ScFilterCreate' in images['libscfiltlo.so'].defs, 'Missing custom style importer')
    require('libscfiltlo.so' not in ordinary, 'Eager spreadsheet filter')
    styles = (stage/'libreoffice/share/calc/styles.xml').read_bytes()
    require(styles and styles + bytes(1) in paths['libsclo.so'].read_bytes(),
            'Bundled Calc styles differ from compiled input')
    problems = {}
    for n in sorted(suite):
        scope = closure([n]) if n == helper else initial | closure([n])
        missing = images[n].refs.difference(*(images[x].defs for x in scope))
        if missing:
            problems[n] = sorted(missing)
    for n, missing in problems.items():
        print(n, len(missing), missing[:6])
    require(not problems, 'Unresolved strong imports')
    print(len(suite), 'office images,', len(images)-len(suite), 'SDK dependencies')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', type=Path)
    parser.add_argument('sdk', nargs='+', type=Path)
    args = parser.parse_args()
    check(args.stage, args.sdk)
