"""Keep parsed layout geometry in Draw without retaining the provider's XML trees."""
from pathlib import Path
import sys

records = '''namespace sd {
struct RelativeBox251 {
    OUString page;
    double values[4];
};
struct LayoutGeometry251 {
    OUString type;
    std::vector<RelativeBox251> boxes;
};
}
'''

reader = '''namespace {
sd::LayoutGeometry251 readGeometry251(const Reference<XNode>& node, bool object)
{
    // Parse only direct children. Preserve list order and first-match semantics.
    auto attribute = [](const Reference<XNamedNodeMap>& attributes, const OUString& key) {
        auto value = attributes->getNamedItem(key);
        if (!value.is())
            throw uno::RuntimeException(u"Missing layout attribute "_ustr + key);
        return value->getNodeValue();
    };
    sd::LayoutGeometry251 entry;
    entry.type = attribute(node->getAttributes(), u"type"_ustr);
    auto children = node->getChildNodes();
    const int n = children->getLength();
    for (int i = 0; i < n; ++i)
    {
        auto child = children->item(i);
        if (child->getNodeName() != (object ? u"object-prop"_ustr : u"presobj"_ustr))
            continue;
        auto attrs = child->getAttributes();
        sd::RelativeBox251 box;
        if (object)
            box.page = attribute(attrs, u"pagekind"_ustr);
        box.values[0] = attribute(attrs, u"relative-height"_ustr).toDouble();
        box.values[1] = attribute(attrs, u"relative-width"_ustr).toDouble();
        box.values[2] = attribute(attrs, u"relative-posX"_ustr).toDouble();
        box.values[3] = attribute(attrs, u"relative-posY"_ustr).toDouble();
        entry.boxes.push_back(std::move(box));
    }
    return entry;
}
}

'''

objects = '''    const auto& entries = static_cast<const SdDrawDocument&>(
        rPage.getSdrModelFromSdrPage()).GetObjectVector();
    for (const auto& entry : entries)
    {
        if (!entry.type.equalsAscii(sObjKind))
            continue;
        for (const auto& box : entry.boxes)
        {
            if (box.page.equalsAscii(sPageKind))
            {
                std::copy_n(box.values, 4, presObjPropValue);
                return;
            }
        }
    }'''

layouts = '''    const auto& layouts = static_cast<const SdDrawDocument&>(
        rPage.getSdrModelFromSdrPage()).GetLayoutVector();
    auto selected = std::find_if(layouts.begin(), layouts.end(),
        [&](const auto& layout) { return layout.type == sLayoutType; });
    if (selected == layouts.end())
        return;
    int count = 0;
    for (const auto& box : selected->boxes)
    {
        if (count >= MAX_PRESOBJS)
            break;
        const auto& propvalue = box.values;
'''


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def adapt(root):
    header = root/'sd/inc/drawdoc.hxx'
    impl = root/'sd/source/core/drawdoc.cxx'
    page = root/'sd/source/core/sdpage.cxx'
    h, s, p = (file.read_text() for file in (header, impl, page))
    h = once(h, 'namespace com::sun::star::xml::dom { class XNode; }', records)
    for space, expected in [(' ',3),('',1)]:
        key = 'std::vector<css::uno::Reference<'+space+'css::xml::dom::XNode> >'
        if h.count(key) != expected:
            raise ValueError('unexpected layout vector consumers')
        h = h.replace(key,'std::vector<sd::LayoutGeometry251>')
    inc = '#include <com/sun/star/xml/dom/XNodeList.hpp>'
    s = once(s, inc, inc+'\n#include <com/sun/star/xml/dom/XNamedNodeMap.hpp>')
    marker = 'void SdDrawDocument::InitLayoutVector() const'
    s = once(s, marker, reader+marker)
    for name, flag in [('layoutlist','false'), ('objectlist','true')]:
        s = once(s, 'entries.push_back( '+name+'->item(index) );',
                 'entries.push_back(readGeometry251('+name+'->item(index), '+flag+'));')
    a = p.index('    bool bNoObjectFound = true;',p.index('void getPresObjProp('))
    b = p.index('\n}', a)
    if p[a:b].count('GetObjectVector()') != 1 or p[a:b].count('.toDouble()') != 4:
        raise ValueError('unexpected object properties')
    p = p[:a]+objects+p[b:]
    a = p.index('    double propvalue[]', p.index('static void CalcAutoLayoutRectangles('))
    b = p.index('            if(count == 0)',a)
    c = p.index('\n        }\n    }\n}',b)
    if p[a:b].count('GetLayoutVector()') != 1 or p[a:b].count('.toDouble()') != 4:
        raise ValueError('unexpected layout properties')
    math = '\n'.join(line[4:] for line in p[b:c].splitlines())
    p = p[:a]+layouts+math+p[c+len('\n        }'):]
    for file, text in ((header,h),(impl,s),(page,p)):
        file.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
