"""Assemble a fresh SS2 test tree without modifying the existing UFS image."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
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


def service_trees251(image, services):
    # config-files251 stores the common org.openoffice. prefix once.
    # Match both layouts and reject incomplete service tables.
    keys = {key.removeprefix('org.openoffice.').encode('ascii') for key in services}
    found = {key for key in keys if key in image}
    require(not found or found == keys, ('incomplete service registry', sorted(keys - found)))
    return bool(found)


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


def runtime_only(selected):
    # The original replay tree carries a configuration experiment and
    # unversioned SDK linker inputs. Leaving these under the runtime root
    # also makes them appear to be alternate providers in the binding pass.
    trial = Path('libreoffice/test38')
    sdk = Path('libreoffice/sdk')
    history = sorted(rel for rel in selected if trial in rel.parents)
    stamp = sha256()
    for rel in history:
        stamp.update(str(rel.relative_to(trial)).encode() + b'\0')
        stamp.update(bytes.fromhex(digest(selected[rel])))
    if history:
        require(stamp.hexdigest() ==
                '8d1ac44c5300d2b2dc126eb12af6fa9a3f7fd7f11e26ccc60cbed5f938928131',
                'review historical configuration trial')
    aliases = {rel for rel in selected if sdk in rel.parents}
    expected = {sdk/'lib'/('libuno_'+key+'.so') for key in
                ('sal', 'salhelpergcc3', 'cppu', 'cppuhelpergcc3', 'purpenvhelpergcc3')}
    require(aliases <= expected, 'review new SDK files')
    for rel in aliases:
        obj = audit['Image'](selected[rel])
        require(obj.soname == rel.name+'.3' and program/obj.soname in selected,
                ('missing runtime counterpart', rel))
    for rel in [*history, *aliases]:
        del selected[rel]
    print('omitted configuration trial and SDK files', len(history), len(aliases))


def cde_colors(data):
    # cde-only251.py fixes the UI to the automatic scheme. Leave empty
    # groups to the template and keep explicit document settings intact.
    require(sha256(data).hexdigest() ==
            '3ab4b545314550a432e22ca0246f31c934248148beb71b058829154b2c1a7f55',
            'review CDE color defaults')
    end = data.index(b'<node oor:name="COLOR_SCHEME_LIBREOFFICE_LIGHT"')
    automatic = re.sub(rb'<node oor:name="[^"]+"/>', b'', data[:end])
    return automatic + b'</node></node></oor:component-data>'


def arguments(argv, *, process_sampler=False, trace_services=False):
    """The complete SS2 build and diagnostic comparisons share one option list."""
    flags = (
        'runtime-only', 'support-priority', 'direct-sdk', 'self-calls', 'shared-streams', 'constant-xml', 'metadata-slots', 'script-runs', 'model-flags', 'split-forui', 'compact-names', 'module-probes', 'component-index', 'lazy-buckets',
        'calc-breaks', 'client-layout', 'lookup-priority', 'font-iterators', 'defer-menu',
        'filter-defaults', 'direct-registrations', 'desktop-addresses', 'bound-layout',
        'shared-classes', 'local-classes', 'desktop-records', 'desktop-lookups', 'service-bindings', 'support-index', 'provider-index', 'definition-index', 'relative-runs',
    )
    inputs = (
        ('extension-config', 'config_extensions.h'), ('type-layout', 'registry'),
        ('engine-controls', 'engine/original'), ('resident-core', 'desktop/trial'),
        ('service-reads', 'desktop/lookup'),
        ('class-runtime', 'desktop/control'), ('desktop-name-order', 'desktop/names.order'),
        ('runtime-exports', 'runtime/exports'), ('shared-unwind', 'runtime/standard'),
        ('service-unwind', 'runtime/services'), ('document-links', 'runtime/documents'),
        ('registry-unwind', 'runtime/registry'), ('private-unwind', 'runtime/private'),
        ('font-unwind', 'runtime/fonts'), ('shared-fonts', 'graphics/shared-fonts'),
        ('installed-fonts', 'graphics/fonts'), ('graphics-calls', 'graphics/calls'),
        ('drawing-order', 'graphics/ordered'), ('glyph-slots', 'graphics/glyphs'),
        ('verify-context', 'verification/context'), ('xml-operations', 'verification/operations'),
        ('rdf-nodes', 'runtime/nodes'), ('spelling', 'runtime/spelling'),
        ('bibliography', 'runtime/bibliography'),
        ('phase-watch', 'native/watch251'),
        ('interaction-handler', 'native/libsstinteraction.so'), ('font-cache', 'native/font-cache251'),
        ('query-demand', 'native/librdf-lo.so.0'), ('compact-sal', 'native/libuno_sal.so.3'),
        ('calc-dialogs', 'native/libsstscdialogs.so'), ('tag-demand', 'native/libi18nlangtag.so'),
        ('flat-cairo', 'native/libcairo-lo.so.2'), ('motif-metrics', 'native/libvclplug_genlo.so'),
    )
    folders = ('base', 'support', 'engine/raw', 'engine/placed', 'libraries')
    parser = argparse.ArgumentParser(
        description='Full profile: stage-integrated251.py ss2 INPUTS DESTINATION SDK [SDK ...]. '
                    'Use individual switches below for controlled comparisons.')
    for name in (*flags, 'refresh-shared', 'feature-tables'):
        parser.add_argument('--'+name, action='store_true')
    registries = parser.add_mutually_exclusive_group()
    registries.add_argument('--registry-layout', action='store_true')
    for name, _ in inputs:
        group = registries if name == 'type-layout' else parser
        group.add_argument('--'+name, type=Path, required=name == 'extension-config')
    parser.add_argument('--desktop-probe-reference', type=Path)
    parser.add_argument('--private-tables', type=Path, nargs=2, metavar=('CONTROL_TREE','CONTROL_RAW'))
    for folder in folders:
        parser.add_argument(Path(folder).name, type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('sdk', type=Path, nargs='+')
    require(not trace_services or (process_sampler and argv[:1] == ['ss2']),
            'service traces require the SS2 process sampler')
    parser.set_defaults(cde_palette=argv[:1] == ['ss2'],trace_services=trace_services)
    if argv[:1] == ['ss2']:
        full = argparse.ArgumentParser(prog='stage-integrated251.py ss2')
        full.add_argument('--feature-tables', action='store_true')
        full.add_argument('inputs', type=Path)
        full.add_argument('destination', type=Path)
        full.add_argument('sdk', nargs='+')
        args = full.parse_args(argv[1:])
        root = args.inputs.resolve(strict=True)
        require(root.is_dir() and not args.destination.resolve().is_relative_to(root),
                'keep package output outside the input tree')
        for path in root.rglob('*'):
            require(not path.is_symlink() and (path.is_dir() or path.is_file()), path)
        argv = ['--'+name for name in flags]
        if args.feature_tables:
            argv.append('--feature-tables')
        for option, path in inputs:
            require((root/path).exists(), path)
            argv.extend(('--'+option, str(root/path)))
        # Earlier copies silently lose Writer's static destructors after
        # 1024 registrations. Pin the unindexed private SDK input.
        require(digest(root/'base'/program/'libsolcompat.so.1') ==
                'd6a98d05c54068fcb2bbcf59383633ffecbc4202b9bfb044e5c8d7fed2b1ef7c',
                'review the SS2 libsolcompat exit handler implementation')
        # The old watcher reports samples but omits available251 before
        # launch. A valid package must support the launch context check.
        require(digest(root/'native/watch251') ==
                ('a8915b83a912dec77814696771eac8516ed97acfa18cc44b911bcfebabc435a3'
                 if trace_services else '17a59712f935621bba6e8e88d0f192fa55cad1288bb1893b4d82ae9fc7a84a61'
                 if process_sampler else
                 'c5c5043a8e4450d9959f05807f0f023e66a49b4ff2c4398b6f282f618d389102'),
                'review the SS2 phase watcher')
        # The older 4080-byte allocator has the same ABI but conflicts
        # with heap accounting for the 2032-byte banded pool.
        require(digest(root/'native/libuno_sal.so.3') ==
                '223ce62c8afcb49fe88c4a1c42608c737b6e2051ba09fde5d89cf6426a5391af',
                'review the SS2 string allocator')
        # Use the new installation for the SS2 visibility audit. Explicit
        # --private-tables comparisons still supply a separate control tree.
        parser.set_defaults(private_tables=(None, root/'engine/visible'))
        argv.extend(str(root/key) for key in folders)
        argv.extend((str(args.destination), *args.sdk))
    return parser.parse_args(argv)


def replace(out, paths, rel, data):
    """Change only a tracked, unchanged private copy and check the bytes written."""
    target = out/rel
    require(rel in paths and not target.is_symlink() and target.stat().st_nlink == 1
            and digest(target) == paths[rel], rel)
    target.write_bytes(data)
    expected = sha256(data).hexdigest()
    require(digest(target) == expected, rel)
    paths[rel] = expected


# The native bitmap callback changed signature without changing pointer
# size. A mixed desktop/plugin pair must be rejected before installation.
pixel_api = {'sst251_form_v30', 'sst251_begin_form_v30', 'sst251_popup_v4',
             'sst251_embedded_canvas_v2'}
span_api = {'sst251_form_v31', 'sst251_begin_form_v31', 'sst251_popup_v5',
            'sst251_embedded_canvas_v3'}


# The larger command record carries cascades and Xt accelerators. Never
# combine a flat form reader with the nested command producer.
flat_commands = span_api - {'sst251_embedded_canvas_v3'}
# v33 carries subscribed input events, layout expansion and live updates.
# A v32 reader could otherwise accept the same record size and interpret
# growth flags as a frame or input subscriptions as initial focus.
previous_forms = {'sst251_form_v32','sst251_begin_form_v32'}
current_forms = {'sst251_form_v33','sst251_begin_form_v33'}
nested_commands = current_forms | {'sst251_popup_v6'}
nested_api = (span_api-flat_commands) | nested_commands
capture_api = {'sst251_canvas_capture_v1'}
measurement_api = {'sst251_text_extent_v1', 'sst251_list_height_v1'}


# Presentation reads a visible menu row by position. Activation still
# uses the command ID to revalidate sensitivity and submenu ownership.
menu_getters = frozenset('_ZNK4Menu'+str(len(n))+n+'Et' for n in (
    'GetItemId','GetItemText','GetItemBits','GetAccelKey','IsItemChecked','GetItemCommand'))


# Controls, toolbar resources and palette cleanup use the existing Motif, Xt and Xlib.
toolbar_providers = {'libXm.so.3': {'XmCreateSeparator', 'XmListAddItemsUnselected'},
                     'libX11.so.4': {'XFreeColors', 'XChangeWindowAttributes'},
                     'libXt.so.4': {'XtCreateWidget', 'XtGetValues'}}
toolbar_imports = frozenset().union(*toolbar_providers.values())


# The selectors use existing UNO, string and C++ runtimes. Check their
# verified package providers separately from the Motif/X SDK libraries.
choice_providers = {'libstdc++.so.6': '__cxa_guard_abort',
                    'libuno_cppu.so.3': 'cppu_unsatisfied_iquery_msg',
                    'libuno_sal.so.3': 'rtl_ustr_compare_WithLength'}
choice_imports = frozenset(choice_providers.values())

panel_removed = menu_getters | {'XmListAddItemUnselected'}


# The live toolbar dispatches to its owning frame. Verify the overload in
# soffice.bin and the five weak UNO type slots emitted for line-end geometry.
frame_dispatch = ('_ZN10comphelper15dispatchCommandERKN3rtl8OUStringERKN3com3sun4star3uno'
                  '9ReferenceINS6_5frame6XFrameEEERKNS7_8SequenceINS6_5beans13PropertyValueEEERKNS8_INS9_23XDispatchResultListenerEEE')
global_dispatch = ('_ZN10comphelper15dispatchCommandERKN3rtl8OUStringERKN3com3sun4star3uno'
                   '8SequenceINS6_5beans13PropertyValueEEERKNS7_9ReferenceINS6_5frame23XDispatchResultListenerEEE')
line_slots = {'_ZN3com3sun4star3uno8SequenceI'+suffix+'E7s_pTypeE' for suffix in (
    'NS1_3awt5PointE','NS1_7drawing12PolygonFlagsE','NS2_3AnyE',
    'NS3_INS1_3awt5PointEEE','NS3_INS1_7drawing12PolygonFlagsEEE')}
live_providers = {
    'libXm.so.3': {'XmListSetKbdItemPos','XmScaleGetValue','XmTextCopy','XmTextCut',
                   'XmTextFieldGetEditable','XmTextGetEditable','XmTextPaste',
                   'XmToggleButtonGadgetGetState','XmToggleButtonGadgetSetState',
                   'XmWidgetGetBaselines','xmSeparatorWidgetClass','xmArrowButtonGadgetClass'},
    'libX11.so.4': {'XDrawArc','XDrawLine','XDrawLines','XFillPolygon','XSetLineAttributes'},
    'libXt.so.4': {'XtCallCallbacks','XtGetMultiClickTime','XtSetMappedWhenManaged'}}
# Pin the actual SAL versions used by the native toolbar's label conversions,
# numeric command arguments and supplementary character handling.
live_string_versions = dict.fromkeys((
    'rtl_ustr_shortenedCompare_WithLength','rtl_ustr_toInt32','rtl_ustr_valueOfInt32',
    'rtl_str_reverseCompare_WithLength','rtl_str_toInt32','rtl_str_valueOfInt64',
    'rtl_ustr_ascii_compare_WithLength','rtl_ustr_indexOfChar_WithLength',
    'rtl_ustr_valueOfInt64'), '@UDK_3_0_0')
live_string_versions.update(rtl_convertStringToUString='@UDK_3.8',
                            rtl_uString_iterateCodePoints='@UDK_3.6')
live_strings = set(live_string_versions)
live_imports = set().union(*live_providers.values(),live_strings,{frame_dispatch,'strftime'})
live_removed = {'XmCreateMenuBar',global_dispatch}
live_exports = line_slots | {'sst251_ui_v4'}


def motif_contract(old, new, sdk):
    live = 'sst251_ui_v4' in new.defs
    if live:
        require('sst251_ui_v2' in old.defs and 'sst251_ui_v2' not in new.defs and
                live_exports | current_forms <= new.defs and live_imports <= new.refs and
                not live_removed & new.refs, 'incomplete live toolbar ABI')
    if old.refs != new.refs:
        removed,added = panel_removed,toolbar_imports
        if choice_imports & new.refs:
            require(nested_commands <= new.defs and set(choice_providers) <= new.needed,
                    'missing toolbar choice providers')
            added |= choice_imports
        if not (measurement_api & new.defs):
            # Archived 648-653 panels still insert one list item at a time.
            removed,added = menu_getters,toolbar_imports-{'XmListAddItemsUnselected', 'XChangeWindowAttributes'}
        providers = toolbar_providers
        if live:
            removed = removed | live_removed
            added = added | live_imports
            providers = {lib:names | live_providers[lib] for lib,names in providers.items()}
        require(removed <= old.refs and 'XAllocColor' in old.refs
                and new.refs == (old.refs - removed) | added,
                'unexpected Motif imports')
        for lib, names in providers.items():
            provider = next((d/lib for d in sdk if (d/lib).is_file()), None)
            require(lib in old.needed and provider is not None
                    and (names & added) <= audit['Image'](provider).defs,
                    'unexpected Motif imports from '+lib)
    require(all(getattr(old, k) == getattr(new, k)
                for k in ('needed', 'weak_refs', 'soname')),
            'Motif dependencies changed')
    if old.defs != new.defs:
        # A 508 panel already has span callbacks. Older baselines replace
        # the complete pixel callback group in the same link.
        removed,added = old.defs-new.defs,new.defs-old.defs
        if live:
            require('sst251_ui_v2' in removed and live_exports <= added,'unexpected toolbar export set')
            removed -= {'sst251_ui_v2'}
            added -= live_exports
        require((removed==pixel_api and added in (span_api,span_api|measurement_api,span_api|measurement_api|capture_api,nested_api|measurement_api|capture_api))
                or (span_api<=old.defs and removed==flat_commands and
                    added==(nested_commands|measurement_api|capture_api)-old.defs)
                or (not removed and span_api<=old.defs and
                    (added==measurement_api or added==(measurement_api|capture_api)-old.defs)),
                'unexpected Motif export change')


def verify_motif_pair(exports, desktop, current):
    known = pixel_api | span_api | nested_commands | previous_forms | measurement_api | capture_api
    requested = {key for key in known if key.encode('ascii') + b'\0' in desktop}
    require(requested == exports & known and
            (requested in (span_api,span_api|measurement_api,span_api|measurement_api|capture_api,nested_api|measurement_api|capture_api) or (not current and requested==pixel_api)),
            'mixed Motif form, canvas or font interfaces')


def check_canvas_pair(root, current):
    plugin = audit['Image'](root/'libvclplug_genlo.so')
    exports = plugin.defs
    if choice_imports & plugin.refs:
        require(choice_imports <= plugin.refs, 'incomplete toolbar choice imports')
        for library,symbol in choice_providers.items():
            require(library in plugin.needed and symbol in audit['Image'](root/library).defs,
                    'missing toolbar choice binding '+symbol)
    desktop = (root/'soffice.bin').read_bytes()
    verify_toolbar_pair(exports,desktop)
    if 'sst251_ui_v4' in exports:
        require(frame_dispatch in audit['Image'](root/'soffice.bin').defs and
                live_strings <= audit['Image'](root/'libuno_sal.so.3').defs,
                'missing frame or string bindings')
    verify_motif_pair(exports,desktop,current)


def verify_toolbar_pair(exports,desktop):
    interfaces = {'sst251_ui_v2','sst251_ui_v3','sst251_ui_v4'}
    requested = {key for key in interfaces if key.encode('ascii') + b'\0' in desktop}
    expected = 'sst251_ui_v4' if current_forms & exports else 'sst251_ui_v2'
    require(requested == exports & interfaces == {expected}, 'mixed Motif toolbar interfaces')


def link_desktop(args, out, paths, capture=None):
    require(args.direct_registrations and args.private_tables and args.relative_runs,
            'resident core requires a verified integrated control')
    root = out/program
    resident = runpy.run_path(str(here/'resident-stage251.py'))
    calls = runpy.run_path(str(here/'resident-calls251.py'))
    probes = runpy.run_path(str(here/'resident-probes251.py'))
    main, executable = resident['main'], resident['Executable']

    def apply(changes):
        for name, data in changes:
            replace(out, paths, program/name, data)
        resident['verify'](root)

    # Each pass consumes the exact output of its predecessor. Fixed-call
    # destinations and name placement must precede the final address checks.
    control = resident['prepare'](root, args.resident_core, args.class_runtime,
                              shared_streams=args.shared_streams,
                              constant_xml=args.constant_xml, feature_tables=args.feature_tables,
                              metadata_slots=args.metadata_slots, script_runs=args.script_runs,
                              model_flags=args.model_flags,
                              locale_discovery=getattr(args,'locale_discovery',False))
    providers = getattr(args,'providers',None)
    if providers:
        providers.install(args,out,paths,replace,control)
    else:
        apply(control.items())
    if args.direct_sdk:
        dependencies = runpy.run_path(str(here/'direct-sdk251.py'))
        apply(dependencies['prepare'](out,args.sdk))
        if args.self_calls:
            apply(dependencies['resident_clients'](out))
    apply(calls['prepare'](root))
    placed = probes['place'](root, executable((root/main).read_bytes()),
                             args.desktop_name_order if capture is None else None,
                             args.desktop_probe_reference)
    apply([(main, placed.b)])
    if capture is not None:
        # The probe pass has already priced today's imports. Refresh only
        # the spelling order, using the exact bytes of this intermediate.
        order = capture('plain', out, paths)
        profile = runpy.run_path(str(here/'desktop-names251.py'))
        original = placed
        placed = profile['place'](original, probes['streams'](root, original), order)
        require(resident['targets'](placed) == resident['targets'](original),
                'fixed destination changed on refresh')
        apply([(main, placed.b)])
    if args.desktop_addresses:
        address = runpy.run_path(str(here/'desktop-addresses251.py'))
        verify = runpy.run_path(str(here/'check-desktop-addresses251.py'))['verify']
        excluded = address['scope'](out, args.sdk)

        def checked_addresses():
            for name, data in address['prepare'](out, args.sdk):
                cls = executable if name == main else resident['Elf']
                verify(cls((root/name).read_bytes()), cls(data), placed, excluded)
                yield name, data

        apply(checked_addresses())
    if args.bound_layout:
        apply(runpy.run_path(str(here/'bound-layout251.py'))['prepare'](root))
    if args.support_index:
        support = runpy.run_path(str(here/'support-index251.py'))
        for rel, data in support['prepare'](out, support['paths'] + support['optional']):
            replace(out, paths, rel, data)
        resident['verify'](root)
    if args.service_bindings:
        services = runpy.run_path(str(here/'service-bindings251.py'))
        apply(services['prepare'](out, args.sdk))
    if args.desktop_lookups:
        lookups = runpy.run_path(str(here/'desktop-lookups251.py'))
        apply([(main, lookups['prepare'](out, args.sdk))])
    if args.self_calls:
        apply(runpy.run_path(str(here/'self-calls251.py'))['prepare'](out,args.sdk))
    # Price names after service prebinding has removed desktop addresses.
    # Neither later class pass may disturb a support provider's index.
    if args.support_index and args.support_priority:
        for rel, data in support['prioritize'](out):
            replace(out, paths, rel, data)
        resident['verify'](root)
        ordered = support['tables'](out)
    if capture is not None:
        capture('preclass', out, paths)
    if args.shared_classes:
        classes = runpy.run_path(str(here/'shared-classes251.py'))
        apply(classes['prepare'](out, args.sdk, args.service_reads, args.desktop_records))
    if capture is not None:
        capture('shared', out, paths)
    if args.local_classes:
        local = runpy.run_path(str(here/'local-classes251.py'))
        apply(local['prepare'](out, args.sdk))
    if args.support_index and args.support_priority:
        require(ordered == support['tables'](out), 'support lookup layout changed during class binding')


def assemble(args, *, capture=None, wait_service=None, cached_tables=False):
    if capture is not None:
        require(args.local_classes and args.desktop_name_order and not args.desktop_probe_reference,
                'capture requires the full desktop binding chain')
    require(not args.self_calls or (args.desktop_lookups and args.direct_sdk),
            'private library calls require the complete desktop and SDK closure')
    require(not args.direct_sdk or args.resident_core, 'SDK trimming requires the resident desktop')
    require(not args.local_classes or args.desktop_records,
            'local class bindings require the final shared class layout')
    require(not args.desktop_records or args.service_reads,
            'desktop records require service reads')
    require(not args.service_reads or args.shared_classes,
            'service lookup layout requires final desktop and editor bindings')
    require(not args.shared_classes or args.desktop_lookups,
            'shared class addresses require the final desktop lookup stage')
    require(not args.desktop_lookups or args.service_bindings,
            'desktop lookups require final service bindings')
    require(not args.support_priority or args.support_index, 'prioritize indexed support chains only')
    require(not args.service_bindings or args.support_index,
            'service bindings require final desktop and provider indexes')
    require(not args.drawing_order or (args.glyph_slots and args.installed_fonts),
            'SS2 drawing layout requires matched glyph slots and fonts')
    require(not args.glyph_slots or args.graphics_calls,
            'private Pixman slots require --graphics-calls')
    require(not args.support_index or args.bound_layout,
            'shared runtime indexes require --bound-layout')
    require(not args.bound_layout or args.desktop_addresses,
            'bound layout requires --desktop-addresses')
    require(not args.model_flags or args.script_runs,
            'model flags require the script cache desktop')
    require(not args.script_runs or args.metadata_slots,
            'script cache requires the metadata desktop')
    require(not args.metadata_slots or args.constant_xml,
            'fixed metadata slots need the reviewed XML desktop')
    require(not args.constant_xml or args.shared_streams,
            'constant XML tables require the reviewed desktop and editor links')
    require(not args.shared_streams or args.class_runtime,
            'shared streams require both class runtime links')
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
    selected[Path('pipewake/libuno_sal.so.3')] = args.support/'libuno_sal.so.3'
    registry_main = Path('libreoffice/share/registry/main.xcd')
    require((base/registry_main).is_file(), registry_main)
    cache = runpy.run_path(str(here.parent/'cache-budget.py'))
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
    # The launcher and its workload must agree on new vs file-backed runs.
    selected[Path('exercise251.sh')] = here/'exercise251.sh'
    if args.phase_watch:
        selected[Path('watch251')] = args.phase_watch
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
        if tree is not None:
            private['validate'](tree, engine_base, args.raw, audit['Image'])
    if args.font_iterators:
        require(args.engine_controls and args.shared_fonts, 'Missing font iteration controls')
    if args.engine_controls:
        require(args.shared_unwind and args.shared_fonts, 'Missing shared runtime or font build')
        font_raw = args.engine_controls
        for name in modules:
            old = audit['Image'](font_raw/name)
            new = audit['Image'](engine_base/name)
            # Native ODF cleanup no longer creates table services. The old
            # import must disappear from every editor, never from the adapter.
            retired_cleanup = set()
            if cached_tables and name in ('libswlo.so','libsclo.so','libsdlo.so'):
                retired_cleanup.add('_ZN3svx20DropUnusedNamedItemsERKN3com3sun4star3uno9ReferenceINS3_10XInterfaceEEE')
                require(retired_cleanup <= old.refs-new.refs,
                        ('expected removal of drawing table factory cleanup',name))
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
                        old.refs-new.refs-provider.refs-moved == {'dl_iterate_phdr'} | retired_cleanup and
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
            exports = set()
            if name == 'libswlo.so':
                # All callers must agree on the new SwModuleOptions layout.
                for kind in ('Revision', 'Insert', 'Table', 'Misc', 'Compare'):
                    method = 'Get' + kind + 'Config'
                    exports.add(f'_ZNK15SwModuleOptions{len(method)}{method}Ev')
                ui = program/'libswuilo.so'
                before, after = (audit['Image'](path) for path in (base/ui, selected[ui]))
                require(after.refs == before.refs | exports and
                        after.weak_refs == before.weak_refs and after.defs == before.defs and
                        after.needed == before.needed - {'libmsfilterlo.so'} and
                        exports.isdisjoint(old.defs), 'Writer settings UI contract')
            require(old.defs | exports == new.defs and old.needed == new.needed and
                    'libstdc++.so.6' in new.needed and new.weak_refs <= old.weak_refs and
                    new.refs-old.refs == added and
                    'dl_iterate_phdr' in old.refs-new.refs and
                    old.refs-new.refs <= removed | retired_cleanup,
                    ('Unexpected engine relink', name))
    if args.shared_fonts:
        require(args.flat_cairo, 'Shared fonts require the flat Cairo control')
        font = runpy.run_path(str(here/'cairo251/one-font.py'))
        font['select'](args.shared_fonts, selected, base, program, font_raw, audit['Image'])
    selected[Path('office-run.sh')] = here/'office-run.sh'
    if args.cde_palette:
        icons = [f'Lo{app}.{size}.pm' for app in ('Writer','Calc','Draw') for size in 'tml']
        for leaf in ('open.sh', 'office.dt', 'office.fp', 'LoSuite.m.pm', *icons):
            rel = Path('cde251')/leaf
            selected[rel] = here/rel
    for src in selected.values():
        require(src.is_file(), src)
    require((base/program/'soffice.bin').is_file(), 'Missing base launcher')
    for src in base.rglob('*'):
        if src.is_dir():
            require(not src.is_symlink(), src)
        else:
            require(src.is_file(), src)
            selected.setdefault(src.relative_to(base), src)
    locale_demand = runpy.run_path(str(here/'locale-demand251.py'))
    if getattr(args,'sortmenu',None) is not None:
        rel=Path('libreoffice/share/config/soffice.cfg/modules/BasicIDE/ui/sortmenu.ui')
        require(rel not in selected and args.sortmenu.is_file() and not args.sortmenu.is_symlink(),
                'ambiguous shared sort menu')
        selected[rel]=args.sortmenu
    if args.document_links:
        linked = args.document_links/'shared'
        needs_us = locale_demand['small'].encode()+b'\0' in (linked/locale_demand['pool']).read_bytes()
        supplied = {n for n in locale_demand['providers'] if (linked/n).exists()}
        require((needs_us or not args.cde_palette) and
                supplied==(set(locale_demand['providers']) if needs_us else set()),
                'unpaired locale service')
        if needs_us:
            locale_reference = locale_demand['select'](selected,program,linked)
    if args.bibliography:
        require(args.shared_unwind,'bibliography requires the shared database provider')
        bibliography = runpy.run_path(str(here/'bibliography251.py'))
        bibliography['relocate'](selected)
    if args.runtime_only:
        runtime_only(selected)
        presets = runpy.run_path(str(here/'table-presets251.py'))
        presets['select'](selected)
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
                original = '^(pending251|ui251|tree251)'
                require(text.count(original) == 1, 'Review exercise trace selector')
                groups = ['pending251', 'strings251', 'ui251', 'tree251', 'catalog251']
                if args.installed_fonts:
                    groups.extend(('fontdirs251', 'fontmap251'))
                groups.extend(('storage251', 'messages251', 'drawing251', 'editdefaults251'))
                # A registry overlay supersedes the bootstrap copy later
                # in this stage. Select markers from the actual linked helper.
                helper = 'libuno_cppuhelpergcc3.so.3'
                helper_trace = (args.registry_unwind/'shared'/helper if args.registry_unwind
                                else selected[program/helper]).read_bytes()
                if b'factory251 %s' in helper_trace:
                    groups.append('factory251')
                groups.append('schema251')
                desktop_trace = (args.resident_core/'soffice.bin').read_bytes() if args.resident_core else b''
                if b'menurows251 %s ' in desktop_trace:
                    groups.append('menurows251')
                if b'execAdvice251 %lu' in desktop_trace:
                    groups.extend(('execAdvice251', 'MADV_RANDOM', 'module read hint'))
                if b'stockMenu251 %u' in desktop_trace:
                    groups.append('stockMenu251')
                if b'stockCorrections251 %u' in desktop_trace:
                    groups.append('stockCorrections251')
                config_trace = selected[program/'libconfigmgrlo.so'].read_bytes()
                for label in ('discovery251', 'urlFields251', 'predicateFields251',
                              'mediaField251', 'typeRead251'):
                    if label.encode() + b' ' in config_trace:
                        groups.append(label)
                if b'components251 %s ' in helper_trace:
                    groups.append('components251')
                if b'links251 %s ' in helper_trace:
                    groups.append('links251')
                if b'paths251 snapshot ' in desktop_trace:
                    groups.append('paths251')
                text = text.replace(original, '^('+'|'.join(groups)+')')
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
            elif args.cde_palette and rel == Path('lean-profile.xcu'):
                # The sealed base already includes Motif accelerators and
                # the spelling fixture. Apply only the fresh-profile setting.
                defaults = runpy.run_path(str(here/'motif-profile251.py'))['ss2_defaults']
                text = defaults(src.read_text())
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
            elif rel == registry_main:
                data = cache['defaults'](src.read_text(encoding='utf-8'), staged=True).encode('utf-8')
                target.write_bytes(data)
                expected = sha256(data).hexdigest()
            else:
                expected = digest(src)
                shutil.copyfile(src, target)
            target.chmod(0o755 if src.stat().st_mode & 0o111 else 0o644)
            require(not target.is_symlink() and digest(target) == expected, rel)
            paths[rel] = expected
        if wait_service is not None:
            runpy.run_path(str(here/'prng/stage251.py'))['install'](
                out, paths, wait_service, args.sdk, replace)
        # The integrated tree can originate from an older package. Apply
        # the same feature policy as package.sh to the new copy only.
        rel = program/'sofficerc'
        require(digest(out/rel) == paths[rel], rel)
        policy['configure'](args.extension_config, out/rel)
        paths[rel] = digest(out/rel)
        if args.document_links:
            require(args.service_unwind, 'Document layout requires the shared file provider')
        if args.registry_unwind:
            require(args.shared_unwind, 'Registry clients require shared exception runtime')
        if args.service_unwind:
            require(args.shared_unwind, 'Service clients require shared exception runtime')
        if args.font_unwind:
            require(args.shared_unwind and args.shared_fonts, 'Missing shared runtime or font build')
        if args.shared_unwind:
            unwind = runpy.run_path(str(here/'shared-unwind251.py'))
            for name in unwind['stage'](args.shared_unwind, out/program, audit['Image'],
                                        require, args.font_unwind, args.service_unwind,
                                        args.document_links, args.registry_unwind,
                                        trace_services=args.trace_services):
                paths[program/name] = digest(out/program/name)
        if getattr(args,'providers',None):
            name = 'libuno_cppuhelpergcc3.so.3'
            require((out/program/name).read_bytes()==(args.registry_unwind/'shared'/name).read_bytes(),
                    'unexpected registry helper before provider split')
            replace(out,paths,program/name,(args.providers.source/name).read_bytes())
        if args.private_unwind:
            require(args.shared_unwind and args.compact_sal and args.interaction_handler,
                    'Private runtime clients require their matching controls')
            clients = runpy.run_path(str(here/'private-unwind251.py'))
            clients['stage'](args.private_unwind, out, paths, unwind, audit, replace)
        if args.bibliography:
            rel = program/bibliography['name']
            candidate = (args.bibliography/'shared'/rel.name).read_bytes()
            bibliography['validate']((out/rel).read_bytes(),candidate)
            replace(out,paths,rel,candidate)
        if args.spelling:
            require(args.shared_unwind, 'Spelling requires the shared runtime baseline')
            spelling = runpy.run_path(str(here/'hunspell251.py'))
            rel = program/spelling['name']
            spelling['validate'](args.spelling, args.shared_unwind, out/rel, audit['Image'], require)
            replace(out, paths, rel, (args.spelling/'shared'/rel.name).read_bytes())
        if args.rdf_nodes:
            require(args.query_demand and args.shared_unwind and args.direct_registrations,
                    'RDF split requires the integrated service and runtime checks')
            rdf = runpy.run_path(str(here/'rdf-nodes251.py'))
            rel = program/rdf['store']
            rdf['validate'](args.rdf_nodes, out/rel, audit['Image'], require)
            replace(out, paths, rel, (args.rdf_nodes/rel.name).read_bytes())
            rel = program/rdf['nodes']
            require(rel not in paths and not (out/rel).exists(), 'Duplicate RDF nodes')
            shutil.copyfile(args.rdf_nodes/rel.name, out/rel)
            paths[rel] = digest(out/rel)
            rel = program/'services/services.rdb'
            replace(out, paths, rel, rdf['registry']((out/rel).read_bytes()))
        if args.graphics_calls:
            require(args.shared_fonts, 'Shared FreeType required for graphics calls')
            graphics = runpy.run_path(str(here/'cairo251/local-calls.py'))
            graphics['verify'](args.graphics_calls, out/program)
            for name in graphics['names']:
                rel = program/name
                replace(out, paths, rel, (args.graphics_calls/'local'/name).read_bytes())
        if args.installed_fonts:
            rel = program/'libfontconfig-lo.so.1.16.1'
            control, trial = (args.installed_fonts/k/rel.name for k in ('control', 'ordered'))
            require(digest(trial) == 'e10c918f893e525d66e17e0e1aebf205f4370875e449fcfbf0a5fd71975d2120',
                    'review SS2 font layout before replacing the checked link')
            require(control.read_bytes() == (out/rel).read_bytes(), 'wrong font control')
            require((out/'fonts.conf').read_bytes() == (args.installed_fonts/'fonts.conf').read_bytes()
                    and (out/'fonts.conf').read_bytes()+b'\0' in trial.read_bytes(),
                    'compiled font configuration mismatch')
            local = (out/'libreoffice/share/fonts/truetype/fc_local.conf').read_bytes()
            require(local == (args.installed_fonts/'fc_local.conf').read_bytes()
                    and local+b'\0' in trial.read_bytes() and b'fontdirs251 local' in trial.read_bytes(),
                    'compiled local font rules mismatch')
            before, after = map(audit['Image'], (control, trial))
            removed = {'getentropy', 'gettimeofday'}
            added = {'dlclose', 'dlerror', 'dlopen', 'dlsym', 'mmap64', 'munmap'}
            require(before.defs == after.defs and before.weak_refs == after.weak_refs
                    and after.needed == before.needed | {'libdl.so.1'}
                    and before.refs - after.refs == removed and after.refs - before.refs == added,
                    'unexpected Fontconfig dependency change')
            replace(out, paths, rel, trial.read_bytes())
        if args.glyph_slots:
            rel = program/'libpixman-1.so.0'
            control, trial = (args.glyph_slots/k/rel.name for k in ('control', 'trial'))
            require(control.read_bytes() == (out/rel).read_bytes(), 'wrong Pixman control')
            graphics['verify_graphics'](control, trial)
            replace(out, paths, rel, trial.read_bytes())
        if args.drawing_order:
            # The linker checked each function against the exact input
            # library before stripping. Verify both sides again at staging.
            for name, old, new in (
                ('libcairo-lo.so.2',
                 '61268e4c7555a43a2dc079952ca0a145ab7d8392fecc1c1f31dfc4607df66671',
                 '6585290c96ac771722705f091ed06a8b06617cf1c815cc0460be6e929ea5f140'),
                ('libpixman-1.so.0',
                 '6bbd5a627bef124ef156ceebf8c57daedee1975ecd5c78fae342f7083d6747e3',
                 '1169af08d6203f9812a99f78ad06e4f24aa578649233c9098dcd99c3103e4ed7'),
            ):
                rel = program/name
                candidate = args.drawing_order/name
                require(digest(out/rel) == old and digest(candidate) == new,
                        'review SS2 drawing link for '+name)
                graphics['verify_graphics'](out/rel, candidate)
                replace(out, paths, rel, candidate.read_bytes())
        if args.verify_context:
            require(args.shared_unwind, 'Verification service requires shared exception runtime')
            rel = program/'libxmlsecurity.so'
            prior = out/rel
            control, candidate = (args.verify_context/mode/rel.name for mode in ('control', 'candidate'))
            require(control.read_bytes() == prior.read_bytes(), 'Verification service control changed')
            old, new = (audit['Image'](path) for path in (control, candidate))
            require(all(getattr(old,k) == getattr(new,k) for k in ('defs','needed','refs','weak_refs')),
                    'Verification service interface changed')
            replace(out, paths, rel, candidate.read_bytes())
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
            replace(out, paths, rel, candidate.read_bytes())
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
            motif_contract(old, new, args.sdk)
            replace(out, paths, rel, args.motif_metrics.read_bytes())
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
        # The former formula UI still owns four Calc tables until the
        # checked merge above removes its final consumer and its DSO.
        if args.private_tables and tree is None:
            private['validate'](out, engine_base, args.raw, audit['Image'], placed=True)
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
                replace(out, paths, target.relative_to(out), data)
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
                replace(out, paths, target.relative_to(out), data)
        if b'org.openoffice.Setup.Migration.SupportedVersions.set251' in config_image:
            split = runpy.run_path(str(here/'demand-trees251.py'))
            registry = Path('libreoffice/share/registry')
            services = service_trees251(config_image, split['services'])
            for leaf, body in split['plan'](out/registry, service_trees=services).items():
                rel = registry/leaf
                if args.cde_palette and leaf == 'org.openoffice.Office.UI.ColorScheme.ColorSchemes.set251':
                    body = cde_colors(body)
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
            scalars = b'sst-scalars251' in config_image
            members = b'sst-members251' in config_image
            sets = b'sst-sets251' in config_image
            registry = out/'libreoffice/share/registry'
            for target, data in schema['stage'](registry, branches, scalars, members, sets).items():
                replace(out, paths, target.relative_to(out), data)
        if b'sst-default251' in config_image:
            defaults = runpy.run_path(str(here/'branch-index251.py'))
            for target, data in defaults['stage'](out/'libreoffice/share/registry'):
                replace(out, paths, target.relative_to(out), data)
        if b'sst-fields251' in config_image:
            fields = runpy.run_path(str(here/'filter-fields251.py'))
            packed = b'|sst251|' in config_image
            for target, data in fields['stage'](out/'libreoffice/share/registry',packed).items():
                replace(out, paths, target.relative_to(out), data)
        if b'sst-factory251' in config_image:
            require(b'sst-record251' in config_image, 'missing registry record reader')
            for target, data in records['stage'](out/'libreoffice/share/registry', factories=True).items():
                replace(out, paths, target.relative_to(out), data)
        if b'sst-controller251' in config_image:
            require(b'|sst251|' in config_image, 'missing packed record reader')
            controllers = runpy.run_path(str(here/'controller-records251.py'))
            for target, data in controllers['stage'](out/'libreoffice/share/registry'):
                replace(out, paths, target.relative_to(out), data)
        if b'sst-mode251' in config_image:
            require(b'sst-factory251' in config_image, 'missing factory reader')
            target = out/'libreoffice/share/registry/org.openoffice.Office.UI.ToolbarMode.optional'
            data, entries = records['index'](target.read_bytes(), modes=True)
            require(len(entries) == 32, 'incomplete toolbar mode index')
            replace(out, paths, target.relative_to(out), data)
        if args.type_layout:
            for name, data in type_layout251(out/program, args.type_layout).items():
                replace(out, paths, program/name, data)
        if args.registry_layout:
            pack = runpy.run_path(str(here/'registry-layout251.py'))['pack']
            for rel in (program/'types.rdb', program/'types/offapi.rdb'):
                replace(out, paths, rel, pack((out/rel).read_bytes()))
        if args.query_demand:
            for path in (out/program).glob('*.so*'):
                if path.is_file():
                    require(engine not in audit['Image'](path).needed, path)
        if args.shared_fonts:
            font['verify'](out/program, audit['Image'])
        if args.direct_registrations:
            direct = runpy.run_path(str(here/'direct-registrations251.py'))
            rel = program/'services/services.rdb'
            replace(out, paths, rel, direct['resolve'](out/program, (out/rel).read_bytes()))
        if args.resident_core:
            link_desktop(args, out, paths, capture)
            if args.motif_metrics:
                check_canvas_pair(out/program, args.local_classes)
        if args.document_links:
            runpy.run_path(str(here/'document-link251.py'))['verify'](args.document_links,out/program)
            if needs_us:
                locale_demand['verify'](out/program,locale_reference)
        if args.registry_unwind:
            runpy.run_path(str(here/'service-bank251.py'))['verify'](out/program)
        if args.tag_demand:
            for client in (out/program).iterdir():
                if client.is_file() and ('.so' in client.name or client.name == 'soffice.bin'):
                    image = audit['Image'](client)
                    require(not retired.intersection(image.refs | image.weak_refs),
                            ('Removed language hash consumer',client.name))
        if args.drawing_order:
            for name in ('libcairo-lo.so.2', 'libpixman-1.so.0'):
                graphics['verify_placement'](args.drawing_order/name, out/program/name)
            name = 'libfontconfig-lo.so.1.16.1'
            graphics['verify_placement'](args.installed_fonts/'ordered'/name, out/program/name)
        if args.runtime_only:
            presets['verify'](out,paths)
        audit['check'](out, args.sdk)
        (package/'SHA256SUMS').write_text(''.join(f'{v}  {k}\n' for k, v in paths.items()))
        audit['manifest'](package)
        # Publish both the tree and its evidence together.
        package.rename(dest)
        print(len(paths), 'materialized files', dest)


if __name__ == '__main__':
    assemble(arguments(sys.argv[1:]))
