# SPDX-License-Identifier: MPL-2.0
"""Rebuild native ODF streams and Draw proofing against recorded editor inputs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import re
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here.parent/'odf-services.py'))
types = runpy.run_path(str(here/'type-desktop251.py'))
streams = runpy.run_path(str(here/'calc-streams251.py'))
grid = runpy.run_path(str(here/'calc-grid251.py'))
tables = runpy.run_path(str(here/'writer-streams251.py'))
reader = 'sc/source/filter/xml/xmlimprt'
writer = 'sc/source/filter/xml/xmlexprt'
units = {module: (module+'/source/filter/xml/'+stem,)
         for module, (_, _, stem, _, _) in ops['editors'].items()}
units['sc'] += (reader,writer,grid['stem'])
units['sw'] += tuple(tables['units'])
typing = runpy.run_path(str(here/'writer-input251.py'))
mail_entry = 'sw/source/uibase/app/apphdl'
paint = runpy.run_path(str(here/'writer-paint251.py'))
units['sw'] += (*typing['controls'],mail_entry,paint['stem'])
properties = runpy.run_path(str(here/'export-properties251.py'))
for stem in properties['controls']:
    units[stem.split('/')[0]] += (stem,)
proofing = runpy.run_path(str(here/'draw-spelling251.py'))
units['sd'] += (proofing['stem'],)
models = runpy.run_path(str(here/'model-formats251.py'))
for model in models['inputs']:
    units[model.split('/')[0]] += (model,)
item_reader = 'sw/source/filter/xml/xmlitemi'
fixed = Path('/tmp/import249.RoippDLr/fixed')


def original(private, stem):
    if stem == grid['stem']:
        return models['lengths']/'trial'/(stem+'.o')
    if stem in (typing['keyboard'],mail_entry,paint['stem']):
        return models['settings']/'candidate4/objects'/(stem+'.o')
    if stem in typing['glossaries']:
        return Path('/tmp/check/workdir/CxxObject')/(stem+'.o')
    if stem in models['inputs']:
        return models['inputs'][stem][0]/(stem+'.o')
    if stem == proofing['stem']:
        return Path('/tmp/modules57/split')/(stem+'.o')
    if stem == reader:
        return fixed/'xmlimprt.o'
    if stem == item_reader:
        return Path('/tmp/check/workdir/CxxObject')/(stem+'.o')
    return private/'trial'/(stem+'.o')


def replacements(module, output, private):
    return [(original(private,stem),output/'trial'/(stem+'.o')) for stem in units[module]]


def draw_export(text):
    # This is an existence query. Avoid listing every custom property,
    # preserving the original value extraction and propagated UNO errors.
    first = text.index('    const uno::Sequence<beans::Property> lProps = xSourcePropertySet')
    last = text.index('        uno::Any aFromSlideSorter',first)
    text = text[:first]+'''    if (xSourcePropertySet->getPropertySetInfo()->hasPropertyByName(u"slidesorter"_ustr))
    {
'''+text[last:]
    # Keep per-stream filter creation, output and StreamName updates. The
    # arguments hold references to the same live objects throughout Export.
    loop = text.index('            // doc export\n            do')
    first = text.index('                uno::Sequence< uno::Any > aArgs(',loop)
    last = text.index('                uno::Reference< document::XFilter > xFilter(',first)
    args = text[first:last]
    if args.count('<<=')!=5 or 'pServices' in args or 'xDocOut' in args:
        raise ValueError('review Draw stream dependencies')
    return (text[:loop]+''.join(line[4:] if line.startswith('    ') else line
                                for line in args.splitlines(True))+text[loop:first]+text[last:])


def compile_editors(output, private):
    src, build = Path('/src'), Path('/tmp/check')
    output.mkdir()
    stems = [stem for group in units.values() for stem in group]
    table = types['desktop']['recipes'](set(stems), src, build, output/'commands', units)
    for path, text in ops['generate'](src).items():
        if path.parts[0] in units:
            if path.stem=='xmlwrap':
                text = streams['wrapper'](text)
            if path.stem=='sdxmlwrp':
                text = draw_export(text)
            target = output/'changed'/path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('x') as stream:
                stream.write(text)

    for adapter in (proofing,grid,paint):
        path = Path(adapter['stem']+'.cxx')
        (output/'changed'/path).parent.mkdir(parents=True,exist_ok=True)
        with (output/'changed'/path).open('x') as stream:
            stream.write(adapter['transform']((src/path).read_text()))

    for path,text in tables['generate'](src).items():
        with (output/'changed'/path).open('x') as stream:
            stream.write(text)

    # Retain the 249 deferred formula error compiler in both builds. This
    # unit predates the private headers. Recreate its input from source.
    prior_src = output/'prior'
    runpy.run_path(str(here/'calc-import251.py'))['generate'](src,prior_src)
    if (prior_src/'xmlimprt.cxx').read_bytes() != (fixed/'xmlimprt.cxx').read_bytes():
        raise ValueError('review Calc 249 source')
    for stem,source,adapt in [(reader,prior_src/'xmlimprt.cxx',streams['reader']),
                              (writer,src/(writer+'.cxx'),streams['writer'])]:
        with (output/'changed'/(stem+'.cxx')).open('x') as stream:
            stream.write(adapt(source.read_text()))

    # The upstream control moves the cursor before invoking the slot.
    # Keep result set access in Writer, independent of desktop startup.
    path = Path(mail_entry+'.cxx')
    text = (src/path).read_text()
    old = "case FN_MAILMERGE_CURRENT_ENTRY: /* don't move the result set, just update the document */ break;"
    if text.count(old)!=1:
        raise ValueError('review current mail merge record dispatch')
    state = """                // just trigger calling statusChanged() of MMExcludeEntryController
                // resp. MMCurrentEntryController
                rSet.InvalidateItem(nWhich);"""
    if text.count(state)!=1:
        raise ValueError('review mail merge position and exclusion state')
    text = text.replace(state,"""                // Publish the values read by the original toolbar controllers.
                // Do not acquire a connection or move the cursor for a state query.
                auto config = pActView ? pActView->GetMailMergeConfigItem() : nullptr;
                const sal_Int32 position = config ? config->GetResultSetPosition() : 0;
                if (!config)
                    rSet.DisableItem(nWhich);
                else if (nWhich == FN_MAILMERGE_CURRENT_ENTRY)
                    rSet.Put(SfxInt32Item(nWhich, position));
                else if (position > 0)
                    rSet.Put(SfxBoolItem(nWhich, config->IsRecordExcluded(position)));
                else
                    rSet.DisableItem(nWhich);""")
    target = output/'changed'/path
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text('#include <svl/intitem.hxx>\n'+text.replace(old,"""case FN_MAILMERGE_CURRENT_ENTRY:
                    if (const auto* exclude = rReq.GetArg<SfxBoolItem>(FN_MAILMERGE_EXCLUDE_ENTRY))
                    {
                        if (nPos > 0)
                            xConfigItem->ExcludeRecord(nPos, exclude->GetValue());
                        pView->GetViewFrame().GetBindings().Invalidate(FN_MAILMERGE_EXCLUDE_ENTRY);
                        return;
                    }
                    if (const auto* record = rReq.GetArg<SfxInt32Item>(nWhich))
                    {
                        if (record->GetValue()<=0 || record->GetValue()==nPos)
                            return;
                        if (xConfigItem->MoveResultSet(record->GetValue())<=0)
                            return;
                    }
                    break;"""))

    for recipe in (typing, properties):
        for stem in recipe['controls']:
            path = Path(stem+'.cxx')
            target = output/'changed'/path
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('x') as stream:
                stream.write(recipe['transform'](stem,(src/path).read_text()))

    metadata = models['supplier_types'](src)
    for stem in models['inputs']:
        path = Path(stem+'.cxx')
        target = output/'changed'/path
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('x') as stream:
            stream.write(models['transform'](stem,(src/path).read_text(),metadata))

    def compile_pair(stem):
        module = stem.split('/')[0]
        # The active options478 Writer build splits only objects present
        # in modules57/split. apphdl keeps its single .text section.
        split = stem in properties['split'] or stem in models['inputs'] or module=='sd' or stem in (
            reader,writer,grid['stem'],'sw/source/filter/xml/xmlimp',typing['keyboard'])
        unit = (stem, None, 'stock+split' if split else 'stock')
        prior = original(private,stem)
        hashes = [sha256(prior.read_bytes()).hexdigest()]
        if stem==mail_entry and hashes[0]!='85166665e539ded2768a167877013c4148dce296e30a5436eed666d92adeb55c':
            raise ValueError('review active Writer mail merge object')
        if stem==paint['stem'] and hashes[0]!=paint['control']:
            raise ValueError('review Writer edit window input')
        if stem==grid['stem'] and hashes[0]!=grid['control']:
            raise ValueError('review split Calc grid input')
        if stem in properties['controls'] and hashes[0]!=properties['controls'][stem]:
            raise ValueError(('review property object',stem))
        if stem in typing['controls'] and hashes[0]!=typing['controls'][stem]:
            raise ValueError(('review Writer input object',stem))
        if stem in models['inputs'] and hashes[0]!=models['inputs'][stem][1]:
            raise ValueError(('review document model input',stem))
        if stem==proofing['stem'] and hashes[0]!='b5ef1a1968bca719b9fc199f29f05dbb45b5e634ff5df80ed0222693e19a69a8':
            raise ValueError('review split Draw proofing input')
        for mode in ['control','trial']:
            new = output/mode/(stem+'.o')
            new.parent.mkdir(parents=True,exist_ok=True)
            stock = stem in typing['controls'] or stem in (mail_entry,paint['stem'],reader,item_reader,proofing['stem'],models['writer'],grid['stem'])
            overlay = None if stock else private/'normal'
            flags = types['command'](table,src,build,None,unit,new,overlay)
            if stem in (typing['keyboard'],mail_entry,paint['stem']):
                flags[1:1] = ['-I'+str(models['settings']/'candidate/sw/inc'),
                              '-I'+str((src/stem).parent)]
            if stem in models['inputs'] or stem==grid['stem']:
                flags.insert(1,'-I'+str(models['lengths']/'patched/include'))
                if stem == models['writer']:
                    flags[2:2] = ['-I'+str(models['settings']/'candidate/sw/inc'),
                                  '-I'+str((src/stem).parent)]
            if stem==reader:
                flags[flags.index('-c')+1] = str(fixed/'xmlimprt.cxx')
                flags.append('-I'+str((src/stem).parent))
            if mode == 'trial':
                changed = output/'changed'
                flags[flags.index('-c')+1] = str(changed/(stem+'.cxx'))
                flags[1:1] = ['-iquote', str((src/stem).parent), f'-fmacro-prefix-map={changed}={src}']
                # Only the XML units use the inline cached-table visitors.
                # Model sources also include the original header indirectly
                # via sibling headers such as sc/inc/optuno.hxx.
                if stem not in (grid['stem'],mail_entry,paint['stem']) and stem not in models['inputs'] and stem not in typing['controls'] and stem not in properties['controls']:
                    flags.insert(1,'-I'+str(changed/module/'inc'))
            subprocess.run(flags,check=True,cwd=src)
            hashes.append(sha256(new.read_bytes()).hexdigest())
        if hashes[0]!=hashes[1] or hashes[1]==hashes[2]:
            raise ValueError(('review editor control or stale trial',stem,hashes))
        return '\t'.join([stem,*hashes])+'\n'

    with ThreadPoolExecutor(max_workers=2) as pool:
        (output/'objects.tsv').write_text(''.join(pool.map(compile_pair,stems)))


def substitute(module, active, output, private):
    name = 'lib'+module+'lo.so'
    pairs = replacements(module,output,private)
    for old,new in pairs:
        control = output/'control'/new.relative_to(output/'trial')
        if old.read_bytes()!=control.read_bytes() or old.read_bytes()==new.read_bytes():
            raise ValueError(('stale ODF object',old))
    folder = output/'links'/module
    folder.mkdir(parents=True)
    for suffix, boundary in [('.list', r'(?=\s|$)'), ('.ld', r'(?=\s*\()')]:
        path = name+suffix
        text = (active/path).read_text()
        for old,new in pairs:
            changed, count = re.subn(r'(?<!\S)'+re.escape(str(old))+boundary,lambda _:str(new),text)
            if not count or (suffix=='.list' and count!=1) or str(old) in changed or str(new) in text:
                raise ValueError(('review ODF object placement',path,old,count))
            text = changed
        (folder/path).write_text(text)
    return folder


if __name__ == '__main__':
    compile_editors(*(Path(arg).resolve(strict=False) for arg in sys.argv[1:]))
