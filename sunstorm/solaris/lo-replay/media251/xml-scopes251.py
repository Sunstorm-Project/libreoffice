# SPDX-License-Identifier: MPL-2.0
"""Overlay the framework SAX namespace filter and every instantiating reader."""
from pathlib import Path
from hashlib import sha256

prefix = 'framework/source/'
filter_stem = prefix+'fwe/xml/saxnamespacefilter'
stock = {prefix+s for s in ('fwe/xml/toolboxconfiguration','xml/imagesconfiguration')}
stems = stock | {filter_stem, prefix+'accelerators/acceleratorconfiguration',
                 prefix+'fwe/xml/menuconfiguration',prefix+'fwe/xml/statusbarconfiguration'}
header = Path('reader/xml/saxnamespacefilter251.hxx')
include = '#include <xml/saxnamespacefilter.hxx>'


def inventory(desktop, profile):
    fixed, units = desktop['inventory'](profile)
    for stem in stock:
        key = 'objects/CxxObject/'+stem+'.o'
        if key not in fixed or key in units:
            raise ValueError(('review stock framework consumer',stem))
        units[key] = (stem,None,'speed')
    return units


def apply(src, out, control):
    h = (src/'framework/inc/xml/saxnamespacefilter.hxx').read_bytes()
    if sha256(h).hexdigest()!='367c03a46183d91e01cbfed737c5448b67878c1bc5d57532bf1d831c211c8501':
        raise ValueError('review framework SAX filter declaration')
    text = h.decode()
    if not control:
        text = text.replace('#include <stack>','#include <vector>\n#include <optional>\n#include <utility>')
        text = text.replace('typedef ::std::stack< XMLNamespaces > NamespaceStack;', '''struct Scope
        {
            XMLNamespaces bindings;
            std::size_t depth = 1;
            // Attribute names ignore default namespaces. Keep these keys separate.
            OUString element, expandedElement, attribute, expandedAttribute;
            OUString expand(const OUString& name, bool isAttribute)
            {
                OUString& key = isAttribute ? attribute : element;
                OUString& value = isAttribute ? expandedAttribute : expandedElement;
                if (key != name || name.isEmpty())
                {
                    value = isAttribute ? bindings.applyNSToAttributeName(name)
                                        : bindings.applyNSToElementName(name);
                    key = name;
                }
                return value;
            }
        };
        using NamespaceStack = std::vector<Scope>;''')
    (out/header).parent.mkdir(parents=True,exist_ok=True)
    (out/header).write_text(text)
    for stem in sorted(stems):
        path = Path(stem+'.cxx')
        original = (src/path).read_text()
        if original.count(include)!=1:
            raise ValueError(('review SAX consumer',path))
        data = original
        if stem==filter_stem:
            if sha256(original.encode()).hexdigest()!='0ef1a9a5c0de7bd3d3c48994f30243cf8c95ae817386d0bbdadcff708f8d7ae8':
                raise ValueError('review framework SAX filter definitions')
            if not control:
                a = data.index('    XMLNamespaces aXMLNamespaces;')
                b = data.index('void SAL_CALL SaxNamespaceFilter::characters',a)
                data = data[:a]+Path(__file__).with_suffix('.inc').read_text()+'\n'+data[b:]
        if not control:
            data = data.replace(include,'#include <xml/saxnamespacefilter251.hxx>')
        dest = out/'changed'/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('x') as stream:
            stream.write(data)


def commands(desktop, log, stems, src, build):
    # The two stock objects are absent from the overlay log. Their fwk
    # gbuild flags match menuconfiguration except for source and output.
    # Reproduce both archived objects before accepting either replacement.
    table = desktop['commands'](log,stems-stock,src,build)
    reference = table[prefix+'fwe/xml/menuconfiguration']
    for stem in stock:
        args = reference.copy()
        args[args.index('-c')+1] = str(src/(stem+'.cxx'))
        args[args.index('-o')+1] = str(build/'workdir/CxxObject'/(stem+'.o'))
        table[stem] = args
    return table
