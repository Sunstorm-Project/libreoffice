"""Assemble a fresh SS2 test tree without modifying the existing UFS image."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import sys

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here/'check-program251.py'))
require = audit['require']
program = Path('libreoffice/program')
modules = ('libsofficeapp.so', 'libswlo.so', 'libsclo.so', 'libsdlo.so')
tables = runpy.run_path(str(here/'locale-tables251.py'))['libraries']()
libraries = ('libi18npoollo.so', 'libsstcalendar.so', *tables,
             'libconfigmgrlo.so', 'libpackage2.so', 'libxstor.so', 'libfilterconfiglo.so',
             'libunoidllo.so', 'libbootstraplo.so', 'libsstidl.so', 'libsstlegacy.so',
             'libuno_cppuhelpergcc3.so.3', 'libsstpngwrite.so', 'libsstsign.so', 'libsstlanguage.so',
             'libicglo.so', 'libtextconversiondlgslo.so',
             'libsmlo.so', 'libooxlo.so', 'libsstmathread.so',
             'libsstpptin.so', 'libsstpptout.so',
             'libmsfilterlo.so', 'libswuilo.so',
             'libcuilo.so', 'liborcus-parser-0.21.so.0', 'libscfiltlo.so',
             'libsw_writerfilterlo.so', 'libvclplug_genlo.so')


def digest(path):
    h = sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(262144), b''):
            h.update(block)
    return h.hexdigest()


def type_layout251(program_dir, prepared):
    # Both providers must come from the same round-trip-checked writer run.
    # Match the actual unmodified input in this stage before accepting output.
    files = ('types.rdb', 'types/offapi.rdb')
    result = {name: (prepared/name).read_bytes() for name in files}
    for side in ('input', 'output'):
        lines = []
        for name in files:
            value = (digest(program_dir/name) if side == 'input'
                     else sha256(result[name]).hexdigest())
            lines.append(value + '  ' + name + '\n')
        require((prepared/(side+'.sha256')).read_bytes() == ''.join(lines).encode('ascii'),
                'different type layout '+side)
    return result


def assemble(args):
    require(not args.glyph_slots or args.graphics_calls,
            'private Pixman slots require --graphics-calls')
    require(not args.support_index or args.bound_layout,
            'shared runtime indexes require --bound-layout')
    require(not args.bound_layout or args.desktop_addresses,
            'bound layout requires --desktop-addresses')
    require(not args.class_runtime or args.resident_core,
            'class runtime requires --resident-core and its prior raw link')
    require(not args.desktop_addresses or args.resident_core,
            'desktop addresses need the matched fixed executable')
    require(not args.desktop_probe_reference or args.desktop_name_order,
            'desktop probe reference requires --desktop-name-order')
    require(not args.desktop_name_order or args.resident_core,
            'desktop name order requires --resident-core')
    if (args.placed/'requires-definition-index').exists():
        require(args.definition_index, 'caller placement requires --definition-index')
    policy = runpy.run_path(str(here.parent/'extension-policy.py'))
    dest = args.destination.absolute()
    require(not dest.exists() and not dest.is_symlink(), dest)
    base = args.base.resolve()
    require(not dest.resolve().is_relative_to(base), 'Destination inside base')
    selected = {program/n: args.placed/n for n in modules}
    selected.update({program/n: args.libraries/n for n in libraries})
    if args.interaction_handler:
        handler = runpy.run_path(str(here/'interaction-demand251.py'))
        selected[program/handler['library']] = args.interaction_handler
    for name in ('exercise251.sh', 'pipewake/libuno_sal.so.3',
                 'libreoffice/share/registry/main.xcd'):
        selected[Path(name)] = args.support/Path(name).name
    if args.compact_sal:
        rel = Path('pipewake/libuno_sal.so.3')
        prior = selected[rel]
        require(digest(prior)=='2f159f0ed99e159a1fd1794dc530202ce97ea392d492aecbeae7f66f1732a382',
                'Review active SAL control')
        a,b = (audit['Image'](p) for p in (prior,args.compact_sal))
        require(all(getattr(a,k)==getattr(b,k) for k in ('defs','refs','weak_refs','needed')),
                'SAL interface drift')
        marker = b'strings251 step='
        require(marker in prior.read_bytes() and marker not in args.compact_sal.read_bytes(),
                'Review string diagnostics')
        selected[rel] = args.compact_sal
    if args.phase_watch:
        selected[Path('watch251')] = args.phase_watch
        selected[Path('exercise251.sh')] = here/'exercise251.sh'
    if args.installed_fonts:
        require(args.font_cache and args.graphics_calls and args.phase_watch,
                'installed fonts require the setup utility, graphics link and workload trace')
        selected[program/'libsstfontrules.so'] = args.installed_fonts/'libsstfontrules.so'
    if args.font_cache:
        require(args.shared_fonts and args.font_cache.stat().st_mode & 0o100,
                'Native font setup requires the installed Fontconfig build')
        selected[Path('font-cache251')] = args.font_cache
        selected[Path('font-setup251.sh')] = here/'font-setup251.sh'
        selected[Path('fonts.conf')] = here/'fonts.conf'
    if args.query_demand:
        rel = program/'librdf-lo.so.0'
        engine = 'librasqal-lo.so.3'
        old, new, provider = (audit['Image'](p) for p in
                              (base/rel, args.query_demand, base/program/engine))
        calls = {n for n in old.refs if n.startswith('rasqal_')}
        require(len(calls)==50 and calls <= provider.defs and engine in old.needed,
                'Review private Rasqal calls')
        require(old.defs == new.defs and old.weak_refs == new.weak_refs and
                new.needed == (old.needed-{engine})|{'libdl.so.1'} and
                new.refs == (old.refs-calls)|{'dlopen','dlclose','dlsym','dlerror'},
                'Review Redland ABI')
        data = args.query_demand.read_bytes()
        require(all(n.encode()+bytes(1) in data for n in calls|{engine}), 'Missing query binding')
        selected[rel] = args.query_demand
    if args.flat_cairo:
        name = program/'libcairo-lo.so.2'
        require(digest(base/name) == 'b56718c77c43a6978898211d2f716f435973b947402c77969509812ef01055a7',
                'Review installed Cairo control')
        old, new = (audit['Image'](p) for p in (base/name, args.flat_cairo))
        require(old.needed == new.needed and old.defs == new.defs and old.refs == new.refs
                and old.weak_refs == new.weak_refs, 'Cairo ABI mismatch')
        selected[name] = args.flat_cairo
    if args.tag_demand:
        require(args.shared_unwind, 'Language helper requires shared exception runtime')
        rel = program/'libi18nlangtag.so'
        tags = 'liblangtag-lo.so.1'
        calls = set(runpy.run_path(str(here/'tag-demand251.py'))['calls'])
        old,new,parser = (audit['Image'](f) for f in (base/rel,args.tag_demand,base/program/tags))
        added = {'osl_loadModuleRelativeAscii','osl_getAsciiFunctionSymbol','osl_unloadModule',
                 '_ZTISt13runtime_error','_ZNSt13runtime_errorC1EPKc','_ZNSt13runtime_errorD1Ev',
                 '__cxa_free_exception','__wrap__Unwind_Resume'}
        # Removing getKnowns drops precisely two template destructors.
        table = ('_ZNSt10_HashtableIN3rtl8OUStringES1_SaIS1_ENSt8__detail9_IdentityESt8equal_'
                 'toIS1_ESt4hashIS1_ENS3_18_Mod_range_hashingENS3_20_Default_ranged_hashENS3_'
                 '20_Prime_rehash_policyENS3_17_Hashtable_traitsILb1ELb1ELb1EEEE')
        retired = {table+'D1Ev', table+'D2Ev'}
        no_hash = {'.urem', 'rtl_ustr_hashCode_WithLength',
                   '_ZNKSt8__detail20_Prime_rehash_policy14_M_need_rehashEjjj'}
        require(new.defs < old.defs and old.defs-new.defs==retired and
                old.weak_refs==new.weak_refs and
                old.needed-new.needed=={tags,'libxml2.so.16'} and new.needed<=old.needed and
                old.refs & parser.defs == calls and new.refs-old.refs==added and
                old.refs-new.refs==calls|no_hash|{'dl_iterate_phdr','.div','.umul'}, 'Language tag interface')
        data = args.tag_demand.read_bytes()
        require(all(n.encode()+bytes(1) in data for n in calls|{tags}), 'Missing tag binding')
        selected[rel] = args.tag_demand
    formula_ui = 'libforuilo.so'
    if args.split_forui:
        require(args.calc_dialogs and args.shared_unwind, 'Missing Calc dialog build')
        former = audit['Image'](base/program/formula_ui)
    if args.calc_dialogs:
        require(args.engine_controls, 'Calc dialogs require engine controls')
        selected[program/'libsstscdialogs.so'] = args.calc_dialogs
    font_raw = args.raw
    engine_base = args.raw
    if args.calc_breaks:
        require(args.private_tables and args.lazy_buckets and args.client_layout,
                'Calc break layout requires private tables and both lookup passes')
    if args.private_tables:
        require(args.engine_controls, 'Private tables require engine controls')
        tree, engine_base = args.private_tables
        private = runpy.run_path(str(here/'private-tables251.py'))
        private['validate'](tree, engine_base, args.raw, audit['Image'])
    if args.font_iterators:
        require(args.engine_controls and args.shared_fonts, 'Missing font iteration controls')
    if args.engine_controls:
        require(args.shared_unwind and args.shared_fonts, 'Missing shared runtime or font build')
        font_raw = args.engine_controls
        for name in modules:
            old = audit['Image'](font_raw/name)
            new = audit['Image'](engine_base/name)
            if args.calc_dialogs and name == 'libsclo.so':
                provider = audit['Image'](args.calc_dialogs)
                moved = former.defs if args.split_forui else set()
                dropped = {formula_ui} if args.split_forui else set()
                extra = {'_Z8ForResId11TranslateId'} if args.split_forui else set()
                if args.split_forui:
                    require(not (new.refs & moved) and (provider.refs & moved) <= new.defs and
                            'formula/ui/formuladialog.ui'.encode('utf-16-be') in args.calc_dialogs.read_bytes() and
                            'formula/ui/formuladialog.ui'.encode('utf-16-be') not in (args.raw/name).read_bytes(),
                            'Review wizard placement')
                require(provider.defs == {'sst_calc_dialog_v1'} and
                        provider.needed == new.needed | {name} and
                        'libsstscdialogs.so' not in new.needed and
                        old.needed-dropped == new.needed and new.weak_refs <= old.weak_refs and
                        new.refs-old.refs == {'__wrap__Unwind_Resume'} | extra and
                        old.refs-new.refs-provider.refs-moved == {'dl_iterate_phdr'} and
                        new.defs-old.defs <= provider.refs | moved and
                        all(s.startswith(('_ZSt','_ZNSt','_ZNKSt')) for s in old.defs-new.defs) and
                        not any('10FormulaDlg' in s for s in new.refs) and
                        (args.split_forui or any('10FormulaDlg' in s for s in provider.refs)),
                        'Calc dialog boundary changed')
                continue
            added = {'__wrap__Unwind_Resume'}
            removed = {'dl_iterate_phdr', 'abort', 'malloc', 'free'}
            if args.font_iterators and name == 'libsofficeapp.so':
                iterators = {'FcPatternIter' + suffix for suffix in
                             ('GetValue', 'GetObject', 'IsValid', 'Next', 'Start')}
                iterators.add('FcValueEqual')
                fc = 'libfontconfig-lo.so.1.16.1'
                require(fc in new.needed and 'FcPatternEqual' in old.refs-new.refs and
                        iterators <= audit['Image'](args.shared_fonts/'shared'/fc).defs,
                        'Fontconfig iterator contract changed')
                added.update(iterators)
                removed.add('FcPatternEqual')
            require(old.defs == new.defs and old.needed == new.needed and
                    'libstdc++.so.6' in new.needed and new.weak_refs <= old.weak_refs and
                    new.refs-old.refs == added and
                    'dl_iterate_phdr' in old.refs-new.refs and
                    old.refs-new.refs <= removed,
                    ('Unexpected engine relink', name))
    if args.shared_fonts:
        require(args.flat_cairo, 'Shared fonts require the flat Cairo control')
        font = runpy.run_path(str(here/'cairo251/one-font.py'))
        font['select'](args.shared_fonts, selected, base, program, font_raw, audit['Image'])
    selected[Path('office-run.sh')] = here/'office-run.sh'
    for src in selected.values():
        require(src.is_file(), src)
    require((base/program/'soffice.bin').is_file(), 'Missing base launcher')
    for src in base.rglob('*'):
        if src.is_dir():
            require(not src.is_symlink(), src)
        else:
            require(src.is_file(), src)
            selected.setdefault(src.relative_to(base), src)
    # The historical base includes the GL dispatch library. Reject any
    # remaining clients, including optional weak imports, before omitting it.
    selected.pop(program/'libepoxy.so', None)
    for rel, src in selected.items():
        if rel.parent != program or ('.so' not in rel.name and rel.name != 'soffice.bin'):
            continue
        image = audit['Image'](src)
        require('libepoxy.so' not in image.needed, rel)
        require(not any(n.startswith('epoxy_') for n in image.refs | image.weak_refs), rel)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        package = Path(tmp)/'package'
        package.mkdir()
        out = package/'tree'
        out.mkdir()
        paths = {}
        for rel, src in sorted(selected.items()):
            target = out/rel
            target.parent.mkdir(exist_ok=True, parents=True)
            if rel == Path('exercise251.sh') and args.phase_watch:
                text = src.read_text()
                require(text.count('set -eu\n') == 1 and 'failed251 ' in text,
                        'Missing failure reporting in marked exercise')
                text = text.replace('set -eu\n', 'set -eu\nexport SST251_UI_TRACE=1\n')
                text = text.replace('^(pending251|ui251|tree251)', '^(pending251|strings251|ui251|tree251|catalog251|storage251|schema251)')
                if args.installed_fonts:
                    require(text.count('|storage251') == 1, 'missing font trace group')
                    text = text.replace('|storage251', '|fontdirs251|fontmap251|storage251')
                if b'factory251 %s' in selected[program/'libuno_cppuhelpergcc3.so.3'].read_bytes():
                    require(text.count('|storage251') == 1, 'Missing factory trace group')
                    text = text.replace('|storage251', '|storage251|factory251')
                if b'discovery251 filters=' in selected[program/'libconfigmgrlo.so'].read_bytes():
                    require(text.count('|schema251)') == 1, 'Missing discovery trace group')
                    text = text.replace('|schema251)', '|schema251|discovery251)')
                if args.resident_core and b'menurows251 %s ' in (args.resident_core/'soffice.bin').read_bytes():
                    require(text.count('|schema251') == 1, 'Missing menu trace group')
                    text = text.replace('|schema251', '|schema251|menurows251')
                target.write_text(text)
                subprocess.run(['bash', '-n', target], check=True)
                expected = sha256(text.encode()).hexdigest()
            elif args.font_cache and rel == Path('fonts.conf'):
                user = ' <cachedir>~/.cache/fontconfig</cachedir>'
                text = src.read_text()
                require(text.count(user) == 1 and text.count('<cachedir>') == 1,
                        'Review target cache precedence')
                text = text.replace(user, ' <cachedir>/var/lo37-fc</cachedir>\n'+user)
                target.write_text(text)
                expected = sha256(text.encode()).hexdigest()
            elif rel == Path('office-run.sh'):
                text = src.read_text()
                require(text.count('set -eu\n') == 1, 'Unexpected launcher')
                if args.defer_menu:
                    require(b'SST251_DEFER_MENU\0' in (args.placed/'libsofficeapp.so').read_bytes(),
                            'Missing menu demand hook')
                    text = text.replace('set -eu\n', 'set -eu\nexport SST251_DEFER_MENU=1\n')
                text = text.replace('set -eu\n', 'set -eu\nexport PIPE251=1 SST251_COMMANDS=1 '
                                    'SST251_FILL=1 SST251_HEADER=1 SST251_FORMULA_DEMAND=1\n')
                target.write_text(text)
                subprocess.run(['bash', '-n', target], check=True)
                expected = sha256(text.encode()).hexdigest()
            elif args.interaction_handler and rel == program/'services/services.rdb':
                data = handler['registry'](src.read_text(encoding='utf-8')).encode('utf-8')
                target.write_bytes(data)
                expected = sha256(data).hexdigest()
            elif rel == Path('libreoffice/share/registry/main.xcd'):
                drawing = runpy.run_path(str(here.parent/'drawing-buffers.py'))
                embedded = runpy.run_path(str(here.parent/'embedded-cache.py'))
                data = embedded['defaults'](drawing['defaults'](src.read_text(encoding='utf-8'))).encode('utf-8')
                target.write_bytes(data)
                expected = sha256(data).hexdigest()
            else:
                expected = digest(src)
                shutil.copyfile(src, target)
            target.chmod(0o755 if src.stat().st_mode & 0o111 else 0o644)
            require(not target.is_symlink() and digest(target) == expected, rel)
            paths[rel] = expected
        # The integrated tree can originate from an older package. Apply
        # the same feature policy as package.sh to the new copy only.
        rel = program/'sofficerc'
        require(digest(out/rel) == paths[rel], rel)
        policy['configure'](args.extension_config, out/rel)
        paths[rel] = digest(out/rel)
        if args.font_unwind:
            require(args.shared_unwind and args.shared_fonts, 'Missing shared runtime or font build')
        if args.shared_unwind:
            unwind = runpy.run_path(str(here/'shared-unwind251.py'))
            for name in unwind['stage'](args.shared_unwind, out/program, audit['Image'], require, args.font_unwind):
                paths[program/name] = digest(out/program/name)
        if args.graphics_calls:
            require(args.shared_fonts, 'Shared FreeType required for graphics calls')
            graphics = runpy.run_path(str(here/'cairo251/local-calls.py'))
            graphics['verify'](args.graphics_calls, out/program)
            for name in graphics['names']:
                rel = program/name
                (out/rel).write_bytes((args.graphics_calls/'local'/name).read_bytes())
                paths[rel] = digest(out/rel)
        if args.installed_fonts:
            rel = program/'libfontconfig-lo.so.1.16.1'
            control, trial = (args.installed_fonts/k/rel.name for k in ('control', 'trial'))
            require(control.read_bytes() == (out/rel).read_bytes(), 'wrong font control')
            require((out/'fonts.conf').read_bytes() == (args.installed_fonts/'fonts.conf').read_bytes()
                    and (out/'fonts.conf').read_bytes()+b'\0' in trial.read_bytes(),
                    'compiled font configuration mismatch')
            before, after = map(audit['Image'], (control, trial))
            removed = {'getentropy', 'gettimeofday'}
            added = {'dlclose', 'dlerror', 'dlopen', 'dlsym', 'mmap64', 'munmap'}
            require(before.defs == after.defs and before.weak_refs == after.weak_refs
                    and after.needed == before.needed | {'libdl.so.1'}
                    and before.refs - after.refs == removed and after.refs - before.refs == added,
                    'unexpected Fontconfig dependency change')
            (out/rel).write_bytes(trial.read_bytes())
            paths[rel] = digest(out/rel)
        if args.glyph_slots:
            rel = program/'libpixman-1.so.0'
            control, trial = (args.glyph_slots/k/rel.name for k in ('control', 'trial'))
            require(control.read_bytes() == (out/rel).read_bytes(), 'wrong Pixman control')
            graphics['verify_slots'](control, trial)
            (out/rel).write_bytes(trial.read_bytes())
            paths[rel] = digest(out/rel)
        if args.verify_context:
            require(args.shared_unwind, 'Verification service requires shared exception runtime')
            rel = program/'libxmlsecurity.so'
            prior = out/rel
            control, candidate = (args.verify_context/mode/rel.name for mode in ('control', 'candidate'))
            require(control.read_bytes() == prior.read_bytes(), 'Verification service control changed')
            old, new = (audit['Image'](path) for path in (control, candidate))
            require(all(getattr(old,k) == getattr(new,k) for k in ('defs','needed','refs','weak_refs')),
                    'Verification service interface changed')
            prior.write_bytes(candidate.read_bytes())
            paths[rel] = digest(prior)
        if args.xml_operations:
            require(args.verify_context, 'XML operations require the verified context control')
            ops = runpy.run_path(str(here/'xml-operations251.py'))
            rel = program/ops['name']
            prior = out/rel
            require((args.xml_operations/'control.so').read_bytes() == prior.read_bytes(),
                    'XML operations control differs')
            old = audit['Image'](prior)
            candidate = args.xml_operations/rel.name
            new = audit['Image'](candidate)
            require(old.defs == new.defs and old.weak_refs == new.weak_refs and
                    old.needed-new.needed == ops['omit'] and not new.needed-old.needed and
                    old.refs-new.refs == ops['calls'] and new.refs-old.refs ==
                    {'osl_loadModuleRelative','osl_unloadModule','osl_getAsciiFunctionSymbol'},
                    'Unexpected XML operations boundary')
            prior.write_bytes(candidate.read_bytes())
            paths[rel] = digest(prior)
            rel = program/ops['provider']
            require(rel not in paths and not (out/rel).exists(), 'Duplicate XML operations provider')
            shutil.copyfile(args.xml_operations/rel.name, out/rel)
            (out/rel).chmod(0o755)
            paths[rel] = digest(out/rel)
        if args.motif_metrics:
            require(args.font_unwind, 'Motif metrics require integrated font client')
            rel = program/'libvclplug_genlo.so'
            prior = out/rel
            old,new = (audit['Image'](path) for path in (prior,args.motif_metrics))
            require(all(getattr(old,k)==getattr(new,k) for k in ('defs','needed','refs','weak_refs')),
                    'Motif module interface changed')
            prior.write_bytes(args.motif_metrics.read_bytes())
            paths[rel] = digest(prior)
        # Relinking the signature provider restores its upstream curl dependency.
        curl = runpy.run_path(str(here/'curl-stage251.py'))
        curl['stage'](out/program, out/program/'lo_curl.so.4')
        for name in curl['transfer_clients'](out/program):
            paths[program/name] = digest(out/program/name)
        subprocess.run([sys.executable, here/'check-reloc-order251.py', '--include-core',
                        args.raw, out/program], check=True)
        # Verify relocation layout against the raw link before the deliberate
        # DT_NEEDED edit. Only the private staged copies are rewritten.
        merged = runpy.run_path(str(here/'merged-deps251.py'))
        for name in merged['stage'](out/program):
            paths[program/name] = digest(out/program/name)
        if args.split_forui:
            rel = program/'libscuilo.so'
            path = out/rel
            ui = audit['Image'](path)
            require(not ((ui.refs | ui.weak_refs) & former.defs), 'Live scui formula import')
            path.write_bytes(merged['compact'](path.read_bytes(), {formula_ui}, None))
            paths[rel] = digest(path)
            for f in (out/program).glob('*.so*'):
                require(formula_ui not in audit['Image'](f).needed, f)
            # Only remove the fresh staging copy after checking all consumers.
            (out/program/formula_ui).unlink()
            del paths[program/formula_ui]
        if args.query_demand:
            rel = program/'libunordflo.so'
            client = out/rel
            prior = audit['Image'](client)
            require('librdf-lo.so.0' in prior.needed and engine in prior.needed and
                    not ((prior.refs|prior.weak_refs) & provider.defs), 'Direct Rasqal use')
            client.write_bytes(merged['compact'](client.read_bytes(), {engine}, None))
            after = audit['Image'](client)
            require((after.defs,after.refs,after.weak_refs,after.needed) ==
                    (prior.defs,prior.refs,prior.weak_refs,prior.needed-{engine}), rel)
            paths[rel] = digest(client)
        locale = runpy.run_path(str(here/'locale-services251.py'))
        locale['stage_writer'](out/program, merged)
        paths[program/'libswlo.so'] = digest(out/program/'libswlo.so')
        if args.relative_runs:
            runs = runpy.run_path(str(here/'relative-runs251.py'))
            runs['stage'](out/program, modules)
            for name in modules:
                paths[program/name] = digest(out/program/name)
        if args.definition_index:
            runpy.run_path(str(here/'definition-index251.py'))['stage'](out/program, modules)
            for name in modules:
                paths[program/name] = digest(out/program/name)
        if args.refresh_shared:
            layout = runpy.run_path(str(here/'lookup-layout251.py'))
            for name in layout['refresh_shared'](out/program):
                paths[program/name] = digest(out/program/name)
                print('updated private provider layout', name)
        if args.runtime_exports:
            require(args.shared_unwind and not args.refresh_shared, 'Review C++ runtime layout')
            exports = runpy.run_path(str(here/'runtime-exports251.py'))
            exports['stage'](out, args.runtime_exports)
            paths[exports['runtime']] = digest(out/exports['runtime'])
        if args.provider_index:
            # After layout so the table reflects the final symbol indices.
            idx = runpy.run_path(str(here/'definition-index251.py'))
            providers = idx['ops']['shared']
            idx['stage'](out/program, providers)
            for name in providers:
                paths[program/name] = digest(out/program/name)
        if args.compact_names:
            require(args.definition_index, 'Pack strings after definition indexing')
            compact = runpy.run_path(str(here/'compact-names251.py'))
            for name in compact['stage'](out/program):
                paths[program/name] = digest(out/program/name)
        if args.module_probes:
            require(args.compact_names, 'Order module probes after compacting names')
            for name in compact['modules'](out/program):
                paths[program/name] = digest(out/program/name)
        if args.component_index:
            require(args.module_probes and args.provider_index, 'Complete the engine and provider passes first')
            for name in idx['stage_components'](out/program):
                paths[program/name] = digest(out/program/name)
            for name in compact['source_names'](out/program):
                paths[program/name] = digest(out/program/name)
        if args.lazy_buckets:
            require(args.component_index, 'Run after final component layout')
            buckets = runpy.run_path(str(here/'lookup-buckets251.py'))
            # With compact Calc breaks the new link shifts the lazy probe
            # stream. Keep the full comparison gates on both layout passes.
            name = buckets['stage'](out/program, strict=bool(args.private_tables),
                                    minimum=3 if args.calc_breaks else 2)
            paths[program/name] = digest(out/program/name)
        if args.client_layout:
            require(args.lazy_buckets, 'Order client strings after final bucket placement')
            clients = runpy.run_path(str(here/'lookup-clients251.py'))
            seeds = 5 if args.calc_breaks else (2 if args.private_tables else 1)
            name = clients['stage'](out/program, seed_count=seeds)
            paths[program/name] = digest(out/program/name)
        if args.lookup_priority:
            require(args.client_layout, 'Prioritize after final client placement')
            priority = runpy.run_path(str(here/'lookup-priority251.py'))
            for name in priority['stage'](out/program, rank_runtime=bool(args.private_tables)):
                paths[program/name] = digest(out/program/name)
        font_groups = runpy.run_path(str(here/'font-index251.py'))
        if font_groups['index'].encode() in (out/program/'libconfigmgrlo.so').read_bytes():
            registry = Path('libreoffice/share/registry')
            original = registry/font_groups['original']
            require(digest(out/original) == paths.pop(original), original)
            for file in font_groups['stage'](out/registry):
                paths[registry/file] = digest(out/registry/file)
        if args.filter_defaults:
            stage_defaults = runpy.run_path(str(here/'filter-defaults251.py'))['stage']
            for target, data in stage_defaults(out/'libreoffice/share/registry').items():
                rel = target.relative_to(out)
                require(digest(target) == paths[rel], rel)
                target.write_bytes(data)
                paths[rel] = digest(target)
        config_image = (out/program/'libconfigmgrlo.so').read_bytes()
        if '.panels251'.encode('utf-16-be') in config_image or b'.panels251' in config_image:
            panels = runpy.run_path(str(here/'panel-state251.py'))
            for old, new in panels['plan'](out/'libreoffice/share/registry').items():
                rel = old.relative_to(out)
                require(digest(old) == paths[rel], rel)
                old.rename(new)
                paths[new.relative_to(out)] = paths.pop(rel)
        if b'sst-record251' in config_image:
            records = runpy.run_path(str(here/'filter-records251.py'))
            for target, data in records['stage'](out/'libreoffice/share/registry').items():
                rel = target.relative_to(out)
                require(digest(target) == paths[rel], rel)
                target.write_bytes(data)
                paths[rel] = digest(target)
        if b'org.openoffice.Setup.Migration.SupportedVersions.set251' in config_image:
            split = runpy.run_path(str(here/'demand-trees251.py'))
            registry = Path('libreoffice/share/registry')
            for leaf, body in split['plan'](out/registry).items():
                rel = registry/leaf
                if rel.suffix == '.xcd':
                    require(digest(out/rel) == paths[rel], rel)
                    (out/rel).write_bytes(body)
                else:
                    require(rel not in paths, rel)
                    with (out/rel).open('xb') as f:
                        f.write(body)
                paths[rel] = digest(out/rel)
        if b'sst-branch251' in config_image or b'sst-schema251' in config_image:
            schema = runpy.run_path(str(here/'schema-groups251.py'))
            branches = b'sst-branch251' in config_image
            for target, data in schema['stage'](out/'libreoffice/share/registry', branches).items():
                rel = target.relative_to(out)
                require(digest(target) == paths[rel], rel)
                target.write_bytes(data)
                paths[rel] = digest(target)
        if b'sst-fields251' in config_image:
            fields = runpy.run_path(str(here/'filter-fields251.py'))
            for target, data in fields['stage'](out/'libreoffice/share/registry').items():
                rel = target.relative_to(out)
                require(digest(target) == paths[rel], rel)
                target.write_bytes(data)
                paths[rel] = digest(target)
        if args.type_layout:
            for name, data in type_layout251(out/program, args.type_layout).items():
                rel = program/name
                target = out/rel
                require(digest(target) == paths[rel], rel)
                target.write_bytes(data)
                paths[rel] = digest(target)
        if args.registry_layout:
            pack = runpy.run_path(str(here/'registry-layout251.py'))['pack']
            for rel in (program/'types.rdb', program/'types/offapi.rdb'):
                target = out/rel
                require(digest(target) == paths[rel], rel)
                target.write_bytes(pack(target.read_bytes()))
                paths[rel] = digest(target)
        if args.query_demand:
            for path in (out/program).glob('*.so*'):
                if path.is_file():
                    require(engine not in audit['Image'](path).needed, path)
        if args.shared_fonts:
            font['verify'](out/program, audit['Image'])
        if args.direct_registrations:
            direct = runpy.run_path(str(here/'direct-registrations251.py'))
            rel = program/'services/services.rdb'
            target = out/rel
            require(digest(target) == paths[rel], rel)
            target.write_bytes(direct['resolve'](out/program, target.read_bytes()))
            paths[rel] = digest(target)
        if args.resident_core:
            require(args.direct_registrations and args.private_tables and args.relative_runs,
                    'resident core requires a verified integrated control')
            resident = runpy.run_path(str(here/'resident-stage251.py'))
            for name, data in resident['prepare'](
                    out/program, args.resident_core, args.class_runtime).items():
                rel = program/name
                require(digest(out/rel) == paths[rel], rel)
                (out/rel).write_bytes(data)
                paths[rel] = digest(out/rel)
            resident['verify'](out/program)
            calls = runpy.run_path(str(here/'resident-calls251.py'))
            for name, data in calls['prepare'](out/program):
                rel = program/name
                require(digest(out/rel) == paths[rel], rel)
                (out/rel).write_bytes(data)
                paths[rel] = digest(out/rel)
            probes = runpy.run_path(str(here/'resident-probes251.py'))
            rel = program/resident['main']
            require(digest(out/rel) == paths[rel], rel)
            executable = resident['Executable']((out/rel).read_bytes())
            placed = probes['place'](out/program, executable, args.desktop_name_order,
                                     args.desktop_probe_reference)
            (out/rel).write_bytes(placed.b)
            paths[rel] = digest(out/rel)
            resident['verify'](out/program)
            if args.desktop_addresses:
                address = runpy.run_path(str(here/'desktop-addresses251.py'))
                verify = runpy.run_path(str(here/'check-desktop-addresses251.py'))['verify']
                excluded = address['scope'](out,args.sdk)
                exe = resident['Executable']((out/rel).read_bytes())
                for name, data in address['prepare'](out,args.sdk):
                    rel = program/name
                    require(digest(out/rel) == paths[rel], rel)
                    cls = resident['Executable'] if name == resident['main'] else resident['Elf']
                    verify(cls((out/rel).read_bytes()), cls(data), exe, excluded)
                    (out/rel).write_bytes(data)
                    paths[rel] = digest(out/rel)
                resident['verify'](out/program)
                if args.bound_layout:
                    layout = runpy.run_path(str(here/'bound-layout251.py'))
                    for name, data in layout['prepare'](out/program):
                        rel = program/name
                        require(digest(out/rel) == paths[rel], rel)
                        (out/rel).write_bytes(data)
                        paths[rel] = digest(out/rel)
                    resident['verify'](out/program)
        if args.tag_demand:
            for client in (out/program).iterdir():
                if client.is_file() and ('.so' in client.name or client.name == 'soffice.bin'):
                    image = audit['Image'](client)
                    require(not retired.intersection(image.refs | image.weak_refs),
                            ('Removed language hash consumer',client.name))
        if args.support_index:
            support = runpy.run_path(str(here/'support-index251.py'))
            for rel, data in support['prepare'](out):
                target = out/rel
                require(digest(target) == paths[rel], rel)
                target.write_bytes(data)
                paths[rel] = digest(target)
            resident['verify'](out/program)
        audit['check'](out, args.sdk)
        (package/'SHA256SUMS').write_text(''.join(f'{v}  {k}\n' for k, v in paths.items()))
        # Publish both the tree and its evidence together.
        package.rename(dest)
        print(len(paths), 'materialized files', dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--extension-config', type=Path, required=True,
                        help='target config_host/config_extensions.h from this build')
    parser.add_argument('--graphics-calls', type=Path)
    parser.add_argument('--installed-fonts', type=Path)
    parser.add_argument('--glyph-slots', type=Path)
    parser.add_argument('--interaction-handler', type=Path)
    parser.add_argument('--verify-context', type=Path)
    parser.add_argument('--xml-operations', type=Path)
    parser.add_argument('--phase-watch',type=Path)
    parser.add_argument('--font-cache',type=Path)
    parser.add_argument('--query-demand', type=Path)
    parser.add_argument('--motif-metrics', type=Path)
    parser.add_argument('--compact-sal', type=Path)
    parser.add_argument('--tag-demand', type=Path)
    parser.add_argument('--split-forui', action='store_true')
    parser.add_argument('--calc-dialogs', type=Path)
    parser.add_argument('--compact-names', action='store_true')
    parser.add_argument('--module-probes', action='store_true')
    parser.add_argument('--component-index', action='store_true')
    parser.add_argument('--lazy-buckets', action='store_true')
    parser.add_argument('--calc-breaks', action='store_true',
                        help='use the lookup layout for the compact Calc page break build')
    parser.add_argument('--client-layout', action='store_true')
    parser.add_argument('--lookup-priority', action='store_true')
    parser.add_argument('--font-iterators', action='store_true')
    parser.add_argument('--runtime-exports', type=Path)
    parser.add_argument('--engine-controls', type=Path)
    parser.add_argument('--private-tables', type=Path, nargs=2, metavar=('CONTROL_TREE', 'CONTROL_RAW'))
    parser.add_argument('--font-unwind', type=Path)
    parser.add_argument('--shared-unwind', type=Path)
    parser.add_argument('--shared-fonts', type=Path)
    parser.add_argument('--flat-cairo', type=Path)
    parser.add_argument('--defer-menu', action='store_true')
    parser.add_argument('--filter-defaults', action='store_true')
    parser.add_argument('--direct-registrations', action='store_true')
    parser.add_argument('--resident-core', type=Path)
    parser.add_argument('--class-runtime', type=Path, metavar='CONTROL')
    parser.add_argument('--desktop-name-order', type=Path)
    parser.add_argument('--desktop-probe-reference', type=Path)
    parser.add_argument('--desktop-addresses', action='store_true')
    parser.add_argument('--support-index', action='store_true')
    parser.add_argument('--bound-layout', action='store_true')
    registries = parser.add_mutually_exclusive_group()
    registries.add_argument('--registry-layout', action='store_true')
    registries.add_argument('--type-layout', type=Path)
    parser.add_argument('--refresh-shared', action='store_true')
    parser.add_argument('--provider-index', action='store_true')
    parser.add_argument('--definition-index', action='store_true')
    parser.add_argument('--relative-runs', action='store_true')
    for key in ('base', 'support', 'raw', 'placed', 'libraries', 'destination'):
        parser.add_argument(key, type=Path)
    parser.add_argument('sdk', type=Path, nargs='+')
    assemble(parser.parse_args())
