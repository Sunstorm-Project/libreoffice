"""Finalize an inseparable, private SS2 executable and three loadable modules."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import struct

here = Path(__file__).resolve().parent
resident = runpy.run_path(str(here/'resident-core251.py'))
rel = runpy.run_path(str(here/'reloc-order251.py'))
index = runpy.run_path(str(here/'definition-index251.py'))
lookup = rel['ops']
Elf, check, apps, core = (rel[k] for k in ('Elf', 'check', 'apps', 'core'))
Image = resident['Image']
main = 'soffice.bin'


class Executable(Elf):
    image_type = 2


def version(e, i):
    return e.unpack('H', e.sec['.gnu.version'][4]+2*i)[0] if '.gnu.version' in e.sec else 1


def targets(exe):
    # Only uniquely defined strong, default-visible functions in the fixed
    # executable. No version matching, weak resolution, IFUNC or PLT aliases.
    text, size = exe.sec['.text'][3:6:2]
    headers = [exe.unpack('8I', exe.word(28)+32*i) for i in range(exe.unpack('H',44)[0])]
    check(any(t == 1 and flags == 5 and va <= text and text+size <= va+length
              for t, pos, va, _, length, _, flags, _ in headers), 'unmapped executable text')
    counts = Counter(exe.names)
    sec = list(exe.sec).index('.text')
    return {exe.names[i]: value for i, (_,value,span,info,other,sh) in enumerate(exe.sy)
            if (sh == sec and info == 18 and other == 0 and value % 4 == 0 and span
                and text <= value and value+span <= text+size
                and version(exe, i) == 1 and counts[exe.names[i]] == 1)}


def bind_module(elf, definitions):
    # SPARC R_SPARC_32 with A=0 writes S. These slots are already reserved
    # in the file. Keep every PLT, GOT and loader-managed relative entry.
    count, _ = rel['groups'](elf)
    table = elf.sec['.data.rel.ro']
    base, pos, size = table[3:6]
    kept = bytearray()
    fixed = {}
    for v, info, addend in struct.iter_unpack('>III', elf.bytes('.rela.dyn')):
        i = info >> 8
        value = definitions.get(elf.names[i])
        if (value and info & 255 == 3 and not addend and base <= v and v+4 <= base+size
                and elf.sy[i][1:] == (0,0,18,0,0) and version(elf,i) == 1):
            off = pos+v-base
            check(elf.word(off) == 0 and off not in fixed, 'unexpected function slot')
            fixed[off] = value
        else:
            kept.extend(struct.pack('>III', v,info,addend))
    check(fixed, 'no matching module functions')
    # Keep the end of DT_RELA at the original DT_JMPREL. The existing
    # .sstrel initializer points to its own table before the old DT_RELA.
    delta = len(fixed)*12
    data = bytearray(elf.b)
    for off, value in fixed.items():
        struct.pack_into('>I', data, off, value)
    rela = elf.sec['.rela.dyn']
    start = rela[4]
    data[start:start+rela[5]] = bytes(delta)+kept
    edits = {7:delta, 8:-delta}
    for i, (tag, value) in enumerate(struct.iter_unpack('>II',elf.bytes('.dynamic'))):
        if tag in edits:
            struct.pack_into('>I', data, elf.sec['.dynamic'][4]+8*i+4, value+edits.pop(tag))
    check(not edits, 'missing loader tags')
    idx = list(elf.sec).index('.rela.dyn')
    sh = elf.word(32)+40*idx
    check(elf.unpack('10I',sh) == rela, 'unexpected section numbering')
    struct.pack_into('>III',data,sh+12,start+delta,start+delta,rela[5]-delta)
    after = Elf(bytes(data))
    check(rel['groups'](after)[0] == count, 'changed relative prefix')
    check(after.bytes('.rela.dyn') == kept and after.bytes('.rela.plt') == elf.bytes('.rela.plt'),
          'changed loader records')
    # Reconstruct the original image, including the relative run program.
    restored = bytearray(after.b)
    for off, value in fixed.items():
        check(after.word(off) == value, 'wrong target')
        struct.pack_into('>I',restored,off,0)
    for h in (rela, elf.sec['.dynamic']):
        restored[h[4]:h[4]+h[5]] = elf.bytes('.rela.dyn' if h == rela else '.dynamic')
    restored[sh:sh+40] = elf.b[sh:sh+40]
    check(restored == elf.b, 'unrelated module modification')
    print(len(fixed), 'fixed function references')
    return after


def arrange(exe, clients):
    # Reuse the ordinary guarded SysV index and reversible name/symbol
    # placement. The executable is now first in every application's scope.
    indexed, _ = index['generate'](exe)
    def order(e):
        return list(dict.fromkeys(info >> 8 for _,info,_ in lookup['relocations'](e) if info >> 8))
    streams = [lookup['requests'](exe)+lookup['requests'](client) for client in clients]
    eager = [list(lookup['walk'](indexed, stream)) for stream in streams]
    freq = Counter(i for probe in eager for i in set(probe))
    hot = sorted(dict.fromkeys(i for probe in eager for i in probe), key=lambda i: -freq[i])
    later = [e.names[i] for e in [exe,*clients] for i in order(e)]
    sequence = list(dict.fromkeys([*range(exe.ds[7]), *hot, *order(exe),
                                   *lookup['walk'](indexed,later), *range(len(exe.sy))]))
    placed = lookup['place'](indexed,sequence)
    check(targets(placed) == targets(exe), 'function address changed')
    for stream in streams:
        old,new = [lookup['model'](e,stream,32) for e in (exe,placed)]
        check(new < old, ('lookup locality',old,new))
        print('32-page model',old,new)
    return placed


def verify(program):
    names = resident['interface'](program/'services/services.rdb')
    bind = resident['binding'](names)
    factories = (resident['wrapper'], resident['factory'])
    api = set(names) | set(factories)
    for lib, symbol in zip(('libtklo.so', 'libsvtlo.so'), factories):
        forwarder = Image(program/lib)
        check(forwarder.needed == {core} and symbol not in forwarder.defs,
              ('unexpected factory resolution path', lib, symbol))
    x, adapter = Image(program/main), Image(program/core)
    check(api <= x.defs and bind in x.refs and core in x.needed, 'core registration missing')
    check(adapter.defs == api | {bind, '_DYNAMIC', '_GLOBAL_OFFSET_TABLE_', '_PROCEDURE_LINKAGE_TABLE_'}
          and not adapter.needed and not adapter.refs and not adapter.weak_refs,
          'unexpected service adapter ABI')
    exe = Executable((program/main).read_bytes())
    functions = targets(exe)
    check({name.encode() for name in api} <= functions.keys(), 'invalid constructor target')
    # Check the linker's resolved table against the exact staged registration
    # order. A binding to the adapter's own export would recurse on first use.
    table = b''.join(struct.pack('>I', functions[name.encode()])
                     for name in (*factories, *names))
    check(exe.bytes('.data.rel.ro').count(table) == 1, 'wrong component function table')
    check(not any(info & 255 in (19,22) for _,info,_ in lookup['relocations'](exe)),
          'unexpected copy or relative relocation')
    print('executable relocation target pages', len({v//4096 for v,_,_ in
          struct.iter_unpack('>III',exe.bytes('.rela.dyn'))}))


# These four weak template instantiations existed only for the private
# shortcut-to-word map. No client may rely on their disappearance.
def word_exports():
    prefix = ('_ZNSt10_HashtableIN3rtl8OUStringESt4pairIKS1_15SvxAutocorrWordESaIS5_'
              'ENSt8__detail10_Select1stESt8equal_toIS1_ESt4hashIS1_ENS7_18_Mod_range_hashing'
              'ENS7_20_Default_ranged_hashENS7_20_Prime_rehash_policyENS7_17_Hashtable_traitsILb1ELb0ELb1EEEE')
    return {prefix + name for name in (
        '15_M_emplace_uniqIJS1_S4_EEES2_INS7_14_Node_iteratorIS5_Lb0ELb1EEEbEDpOT_',
        '5eraseENS7_20_Node_const_iteratorIS5_Lb0ELb1EEE',
        '5clearEv', '21_M_insert_unique_nodeEjjPNS7_10_Hash_nodeIS5_Lb1EEEj')}


def metadata_exports():
    # The two private OUString -> XNode / vector<XNode> maps are gone.
    prefix = 'St8_Rb_treeIN3rtl8OUStringESt4pairIKS1_'
    one = (prefix + 'N3com3sun4star3uno9ReferenceINS6_3xml3dom5XNodeEEEE'
           'St10_Select1stISD_ESt4lessIS1_ESaISD_EE')
    many = (prefix + 'St6vectorIN3com3sun4star3uno9ReferenceINS7_3xml3dom5XNodeEEESaISD_EEE'
            'St10_Select1stISG_ESt4lessIS1_ESaISG_EE')
    return {'_ZN' + one + '4findERS3_', '_ZNK' + one + '4findERS3_',
            '_ZN' + one + '24_M_get_insert_unique_posERS3_',
            '_ZN' + many + '24_M_get_insert_unique_posERS3_',
            '_ZN' + many + '29_M_get_insert_hint_unique_posESt23_Rb_tree_const_iteratorISG_ERS3_'}



# The script cache no longer instantiates the OUString list and font
# eviction no longer needs the inherited std::exception::what method.
script_list = ('_ZNSt7__cxx1110_List_baseISt4pairIN3rtl8OUStringESt10shared_ptrIKN3vcl4text'
               '15TextLayoutCacheEEENSt3pmr21polymorphic_allocatorISA_EEE8_M_clearEv')
font_exception = '_ZNKSt9exception4whatEv'


def script_contract():
    return Counter({(script_list.encode(),34,0,True,1):1,
                    (font_exception.encode(),18,0,False,1):1})


def script_transition(before, after):
    def records(image):
        return Counter((name, row[3], row[4], bool(row[5]), version(image,i))
                       for i,(name,row) in enumerate(zip(image.names,image.sy,strict=True)))
    expected = script_contract()
    check(records(before) == records(after) + expected and
          set(after.names).isdisjoint(k[0] for k in expected), 'unexpected text cache ABI change')


# The non-empty XModel3 selection no longer builds a set of string views.
model_find = ('_ZNKSt8_Rb_treeISt17basic_string_viewIDsSt11char_traitsIDsEES3_'
              'St9_IdentityIS3_ESt4lessIS3_ESaIS3_EE4findERKS3_')


# The table-style importer was the last user of this weak std::map
# insertion helper. The provider and consumer checks below still apply.
style_insert = ('_ZNSt8_Rb_treeIN3rtl8OUStringESt4pairIKS1_N6xmloff5token12XMLTokenEnumEE'
                'St10_Select1stIS7_ESt4lessIS1_ESaIS7_EE24_M_get_insert_unique_posERS3_')


# After removing the eager page vectors, print3.o no longer emits
# either weak destructor alias for its PropertyToIndexMap on SPARC.
print_destructors = {
    '_ZNSt10_HashtableIN3rtl8OUStringESt4pairIKS1_jESaIS4_ENSt8__detail10_Select1stE'
    'St8equal_toIS1_ESt4hashIS1_ENS6_18_Mod_range_hashingENS6_20_Default_ranged_hash'
    'ENS6_20_Prime_rehash_policyENS6_17_Hashtable_traitsILb1ELb0ELb1EEEED'+variant+'Ev'
    for variant in ('1','2')}


def cache_exports(lost, gained, *, formats=True):
    if formats:
        # The two EnumContext maps had distinct weak insertion helpers.
        # The XML import rewrite no longer emits either weak deque
        # destructor alias. Check all consumers in check_private_exports.
        deque_aliases = {'_ZNSt11_Deque_baseIN3rtl8OUStringESaIS1_EED'+n+'Ev' for n in ('1','2')}
        removed = {style_insert} | print_destructors | deque_aliases | {
            '_ZNSt8_Rb_treeIN3rtl8OUStringESt4pairIKS1_N3vcl11EnumContext'+kind+
            'EESt10_Select1stIS7_ESt4lessIS1_ESaIS7_EE24_M_get_insert_unique_posERS3_'
            for kind in ('7Context','11Application')}
        check(removed <= lost, 'unexpected style, print or context map definitions')
        lost = lost - removed
    # Four owning glyph hash helpers and a path map insertion disappear.
    # The five replacements use references to keys already in the LRU.
    for names, digest in (
            (lost, 'e856cc9d555d520e83f8923965d7a266846f26d97913e51100fe458da3c01188'),
            (gained, '49dc3c179480b28992f79d4bfc30b50dda66570fbee46c8103f748942ed24e7c')):
        check(len(names)==5 and sha256('\n'.join(sorted(names)).encode()).hexdigest()==digest,
              'unexpected desktop cache template change')


def check_private_exports(program, missing, metadata_slots, script_runs=False, model_flags=False,
                          cache=None, *, formats=False):
    expected = word_exports()
    if metadata_slots:
        expected |= metadata_exports()
    if script_runs:
        expected.add(script_list)
    if model_flags:
        expected.add(model_find)
    gained = set()
    if cache is not None:
        exe, gained = cache
        cache_exports(missing-expected, gained, formats=formats)
        weak = [n.decode() for n,row in zip(exe.names,exe.sy,strict=True)
                if row[3:5]==(0x22,0) and row[5] and n.decode() in gained]
        check(Counter(weak)==Counter(gained), 'unexpected cache binding')
    check(expected <= missing and (cache is not None or missing == expected), 'unexpected removed desktop definition')
    old = Elf((program/core).read_bytes())
    weak = [n.decode() for n, row in zip(old.names, old.sy, strict=True)
            if row[3:5] == (0x22, 0) and row[5] != 0 and n.decode() in missing]
    check(Counter(weak) == Counter(missing), 'expected only reviewed private weak functions')
    private = missing | gained
    for path in program.iterdir():
        if path.is_file() and ('.so' in path.name or path.name == main):
            image = Image(path)
            check(private.isdisjoint(image.refs | image.weak_refs),
                  ('removed private template consumer', path.name))


def language_transition(program, old, new):
    # The resident desktop specializes language queries for the shipped
    # provider. Earlier engine-only comparisons have neither Cairo import.
    needed = {'FcPatternGet','FcPatternAdd'}
    if new.refs.isdisjoint(needed):
        return set()
    removed = {'FcGetLangs','FcStrSetDestroy','FcStrSetMember','FcPatternDuplicate'}
    provider = 'libfontconfig-lo.so.1.16.1'
    check(provider in new.needed and needed <= new.refs and
          new.refs.isdisjoint(removed) and new.weak_refs.isdisjoint(needed | removed) and
          {key for key in new.refs-old.refs if key.startswith('Fc')} == needed and
          needed <= Image(program/provider).defs, 'review desktop font queries and rendering')
    return removed


def prepare(program, source, prior=None, *, shared_streams=False, constant_xml=False, feature_tables=False,
            metadata_slots=False, script_runs=False, model_flags=False, locale_discovery=False):
    old, new = Image(program/core), Image((prior or source)/main)
    check(not script_runs or metadata_slots, 'script cache requires the metadata desktop')
    check(not model_flags or script_runs, 'model flags require the script cache desktop')
    removed = language_transition(program, old, new)
    added = {'__wrap_main','__wrap_soffice_main','_start','main','sst_register_core251','__bss_start'}
    cache = None
    if removed:
        gained = new.defs-old.defs-added
        cache = (Executable(((prior or source)/main).read_bytes()),gained)
        added |= gained
    if metadata_slots or old.defs - new.defs or cache:
        check_private_exports(program, old.defs - new.defs, metadata_slots, script_runs, model_flags, cache,
                              formats=feature_tables)
    if script_runs:
        removed.add(font_exception)
    check(new.needed == old.needed | {core}
          and old.refs - new.refs == removed
          and (not script_runs or font_exception not in new.weak_refs), 'core ABI changed')
    check(new.defs-old.defs == added, 'unexpected export')
    if prior is not None:
        runpy.run_path(str(here/'check-class-runtime251.py'))['verify'](program, prior, source)
    exe = Executable((source/main).read_bytes())
    if 'FcGetLangs' in removed:
        runpy.run_path(str(here/'font-tags251.py'))['verify_images'](
            Elf((program/'libfontconfig-lo.so.1.16.1').read_bytes()),exe)
    original = len(Elf((program/core).read_bytes()).bytes('.ctors'))
    check(not feature_tables or constant_xml, 'feature tables require constant XML')
    check(not locale_discovery or feature_tables, 'locale discovery requires deferred feature tables')
    check(not constant_xml or shared_streams, 'invalid XML table profile')
    if shared_streams:
        # The original shared desktop is the ABI reference. The two fixed
        # desktop links and both visibility variants of each editor use
        # stream-init251.py. Check the reviewed counts plus CRT markers.
        # The constant table profile removes 44 XML initializers from the
        # desktop and one from Writer. The ABI reference stays unchanged.
        expected = {'libswlo.so':31 if constant_xml else 32, 'libsclo.so':19, 'libsdlo.so':14}
        # Feature tables remove seventeen constructors. The locale profile
        # also defers the installed language set in zforlist.
        desktop_count = 91 if feature_tables else (108 if constant_xml else 152)
        if locale_discovery:
            desktop_count -= 1
        check(original == (192+2)*4 and prior is not None and
              len(Executable((prior/main).read_bytes()).bytes('.ctors')) ==
              len(exe.bytes('.ctors')) == (desktop_count+2)*4,
              'review desktop stream initializers')
        for name,count in expected.items():
            check(len(Elf((program/name).read_bytes()).bytes('.ctors')) == (count+2)*4,
                  ('review editor stream initializers',name))
    else:
        check(len(exe.bytes('.ctors')) == original, 'changed desktop initializer count')
    definitions = targets(exe)
    modules = {n:bind_module(rel['read_image'](program,n), definitions) for n in apps}
    return {main:arrange(exe,list(modules.values())).b, core:(source/core).read_bytes(),
            **{n:image.b for n,image in modules.items()}}
