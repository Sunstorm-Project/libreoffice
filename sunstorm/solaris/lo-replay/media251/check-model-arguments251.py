# SPDX-License-Identifier: MPL-2.0
"""Compare both XModel3 implementations against the pinned TransformItems branches."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here.parent/'model-arguments.py'))
src = Path(sys.argv[1])
old = (src/recipe['unit']).read_text()
app = (src/recipe['media']).read_text()
new = recipe['transform'](old, app)
for a, b in [(new, app), (old+old, app),
             (old.replace('rProp.Name == "EncryptionData"', 'rProp.Name == "Other"'), app),
             (old.replace('pObjectShell->SetPendingLinkUpdateInfobar();',''), app),
             (old.replace('!seqArgsOld.contains', 'seqArgsOld.contains'), app),
             (old, app.replace('SID_SUGGESTEDSAVEASNAME, false', 'SID_SUGGESTEDSAVEASNAME, true')),
             (old, app.replace('u"FilterName"_ustr, SID_FILTER_NAME', 'u"FilterName"_ustr, SID_DEFAULTFILENAME')),
             (old, app.replace('pItem->QueryValue(aSequ[rArg.aName])', 'false')),
             (old, app.replace('nSlotId == SID_OPENDOC', 'nSlotId == SID_RELOAD')),
             (old, app.replace('SID_PREVIEW, false', 'SID_PREVIEW, true')),
             (old, app.replace('SID_LOCK_SAVE, false', 'SID_LOCK_SAVE, true')),
             (old, app.replace('static_cast<sal_Int16>(pItem->GetValue())', 'pItem->GetValue()'))]:
    try:
        recipe['transform'](a, b)
    except ValueError:
        continue
    raise ValueError('accepted stale model inputs')


def extract(text, name):
    start = text.index('Sequence< beans::PropertyValue > SAL_CALL SfxBaseModel::getArgs2(')
    method = text[start:text.index('\n}', start)+2].replace('SfxBaseModel::getArgs2', 'Model::'+name)
    # Substitutions only for unchanged screen, title and view helpers.
    for key in ('WinExtent', 'PreusedFilterName', 'DocumentBorder'):
        flag = {'WinExtent':'wantExtent', 'PreusedFilterName':'wantFilter',
                'DocumentBorder':'wantBorder'}[key]
        marker = 'u"'+key+'"' if name == 'old' else 'if ('+flag+')'
        a = method.index('\n        {', method.index(marker))
        b = method.index('\n        }', a)+10
        assert method[a:b] in old and method[a:b] in new
        method = method[:a]+'\n            seqArgsNew[u"'+key+'"] <<= true;'+method[b:]
    return method


fields = recipe['fields']
slots, originals, values = [], [], []
for i,key in enumerate(fields):
    rule = (r'if \( const (Sfx\w+Item) \*pItem = rSet.GetItemIfSet\( (SID_\w+), false\) \)\s*'
            r'\{\s*aSequ\[s'+key+r'\] <<= [^;]+;\s*\}')
    match, = list(re.finditer(rule, app))
    kind, slot = match.groups()
    slots.append('constexpr Slot<'+kind+'> '+slot+'{'+str(i)+'};')
    originals.append(match[0].replace('aSequ[s'+key+']', 'aSequ[u"'+key+'"]'))
    value = {'SfxStringItem':'OUString(enabled ? u"Name" : u"")',
             'SfxBoolItem':'enabled', 'SfxUInt16Item':'mode'}[kind]
    values.append(f'inherited.fields[{i}]={kind}{{{value}}}; '
                  f'if(mask&{1<<i})items.fields[{i}]={kind}{{{value}}};')
selection = new[new.index('class RetainArguments251'):new.index('sal_Bool SAL_CALL SfxBaseModel::attachResource(')].split('\n};')[0]+'\n};\n'
# Cover every input key independently of the overlay parser.
constants = dict(re.findall(r'constexpr OUString (\w+) = u"(\w+)"_ustr;',app))
keys = set(re.findall(r'^    \{ .+?, u"(\w+)"_ustr,',app,re.M))
actions = app.split('            if ( aName == sModel )')[1].split('#ifdef DBG_UTIL')[0]
keys.add(constants['sModel'])
for name in re.findall(r'if\s*\(\s*aName == (.*?)\s*\)',actions):
    keys.add(name.strip('"') if name.startswith('"') else constants[name])
assert len(keys)==88
probe = new[new.index('static bool needsMediaItems251'):new.index('sal_Bool SAL_CALL SfxBaseModel::attachResource(')]
assert new.count('needsMediaItems251(')==3
helper = selection + probe + new[new.index('static bool readArgument251('):new.index('Sequence< beans::PropertyValue > SAL_CALL SfxBaseModel::getArgs2(')]
source = (here/'check-model-arguments251.cxx').read_text()
for key, value in dict(INPUTS=','.join('u"'+k+'"' for k in sorted(keys)), READER=recipe['reader'], PAIR=recipe['pair_reader'], SLOTS='\n'.join(slots), ORIGINAL='\n'.join(originals),
                       VALUES='\n'.join(values), KEYS=','.join('u"'+s+'"' for s in fields),
                       METHODS=helper+extract(old, 'old')+'\n'+extract(new, 'now')).items():
    source = recipe['one'](source,'@'+key+'@',value)
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)
    fixture = (here/'check-attached251.cxx').read_text()
    for token, text, start in [('OLD',old,'        Sequence< sal_Int32 > aWinExtent;'),
                               ('NEW',new,'        RetainArguments251 retained(rArgs.getLength());')]:
        first = text.index(start,text.index('SfxBaseModel::attachResource('))
        last = text.index('        SfxMedium* pMedium = pObjectShell->GetMedium();',first)
        fixture = fixture.replace('@'+token+'@',text[first:last])
    fixture = fixture.replace('@SELECTION@',selection)
    subprocess.run(['c++','-std=c++20','-O1','-Wall','-Werror','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',dest/'attached'],
                   input=fixture,text=True,check=True)
    subprocess.run([dest/'attached'],check=True)
    recipe['consumers'](src, dest)
    recipe['pair_consumers'](src, dest)
    for name in ('fwe/helper/titlehelper','services/autorecovery'):
        body = (dest/'framework/source'/(name+'.cxx')).read_text()
        assert body.count(recipe['pair_reader']) == 1 and body.count('read251(') == 2
    for name, (before, after) in recipe['callers'].items():
        file = dest/'framework/source'/(name+'.cxx')
        assert before not in file.read_text() and file.read_text().count(after) == 1
    try:
        recipe['consumers'](dest, dest)
    except ValueError:
        pass
    else:
        raise ValueError('accepted previously rewritten callers')
    binary = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-O1','-Wall','-Werror','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',binary],
                   input=source,text=True,check=True)
    subprocess.run([binary],check=True)
