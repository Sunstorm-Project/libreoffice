"""Defer the two Impress DOM lists independently until SdPage requests one."""
from pathlib import Path
import sys


def adapt(header, source):
    disabled = '    InitLayoutVector();\n    InitObjectVector();\n'
    if disabled not in source:
        raise ValueError('unexpected SdDrawDocument constructor')
    source = source.replace(disabled, '', 1)
    flags = '    bool mbEmbedFontScriptComplex : 1;'
    if header.count(flags) != 1:
        raise ValueError('unexpected SdDrawDocument fields')
    header = header.replace(flags, flags + '''
    mutable bool mbLayoutLoaded : 1 = false;
    mutable bool mbObjectLoaded : 1 = false;''')
    for name, field, nodes in [('Layout','maLayoutInfo','layoutlist'),
                               ('Object','maPresObjectInfo','objectlist')]:
        member = 'std::vector<css::uno::Reference< css::xml::dom::XNode> > '+field+';'
        body = '{ return '+field+'; }'
        decl = 'void Init'+name+'Vector();'
        signature = 'void SdDrawDocument::Init'+name+'Vector()'
        push = field+'.push_back( '+nodes+'->item(index) );'
        if any(header.count(anchor)!=1 for anchor in (member,body,decl)):
            raise ValueError('unexpected header for '+name)
        if source.count(signature)!=1 or source.count(push)!=1:
            raise ValueError('unexpected loader for '+name)
        header = header.replace(member, 'mutable '+member)
        header = header.replace(decl, 'void Init'+name+'Vector() const;')
        header = header.replace(body, '''{
        if (!mb@Loaded)
        {
            Init@Vector();
            mb@Loaded = true;
        }
        return FIELD;
    }'''.replace('@',name).replace('FIELD',field))
        # Keep the original error policy for individual input files. If a
        # provider throws outside that handler, no partial list is published.
        start = source.index(signature)
        end = source.index('\n}', start)
        block = source[start:end].replace(signature, signature+' const')
        anchor = '    const Reference<XDocumentBuilder> xDocBuilder'
        if block.count(anchor)!=1:
            raise ValueError('unexpected builder for '+name)
        block = block.replace(anchor, '    decltype('+field+') entries;\n'+anchor)
        block = block.replace(push, push.replace(field,'entries'))
        source = source[:start]+block+'\n    '+field+'.swap(entries);'+source[end:]
    return header, source


if __name__ == '__main__':
    root = Path(sys.argv[1])
    header = root/'sd/inc/drawdoc.hxx'
    source = root/'sd/source/core/drawdoc.cxx'
    h, s = adapt(header.read_text(), source.read_text())
    header.write_text(h)
    source.write_text(s)
