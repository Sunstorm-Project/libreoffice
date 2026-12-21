# SPDX-License-Identifier: MPL-2.0
"""Share only fully parsed, local, unmodified scalar schema defaults."""
from pathlib import Path
import runpy
import sys

edit = runpy.run_path(str(Path(__file__).with_name('schema-parser251.py')))['edit']


def apply(root):
    # The table is scoped to one parser, including on malformed input.
    # Its slots own the original until all siblings have been installed.
    edit(root, 'xcsparser.hxx',
         ('    ValueParser valueParser_;', '''    static constexpr unsigned emptyKinds251 = TYPE_STRING_LIST + 1;
    rtl::Reference<Node> defaults251_[2 * (emptyKinds251 + 6)];
    void shareDefault251(rtl::Reference<Node>& ref);
    ValueParser valueParser_;'''))
    edit(root, 'xcsparser.cxx',
         ('void XcsParser::endElement(xmlreader::XmlReader const & reader) {', '''
void XcsParser::shareDefault251(rtl::Reference<Node>& ref)
{
    if (Node::staticized251() || ref->kind() != Node::KIND_PROPERTY)
        return;
    auto const& prop = *static_cast<PropertyNode const*>(ref.get());
    auto const* value = prop.localValue251();
    if (!value || prop.isModified() || prop.isExtension()
        || prop.getFinalized() != Data::NO_LAYER || !prop.getDescription().isEmpty())
        return;
    unsigned key = prop.getStaticType();
    if (key >= emptyKinds251)
        return;
    if (value->hasValue())
    {
        // TypeClass must match exactly. Do not use UNO conversions to
        // combine values of different width or any-typed defaults.
        switch (value->getValueTypeClass())
        {
            case css::uno::TypeClass_BOOLEAN:
                if (key != TYPE_BOOLEAN) return;
                key = emptyKinds251 + (*static_cast<sal_Bool const*>(value->getValue()) != 0);
                break;
            case css::uno::TypeClass_LONG:
            {
                if (key != TYPE_INT) return;
                sal_Int32 n = *static_cast<sal_Int32 const*>(value->getValue());
                if (n < -1 || n > 1) return;
                key = emptyKinds251 + 3 + n;
                break;
            }
            case css::uno::TypeClass_STRING:
                if (key != TYPE_STRING || (*static_cast<rtl_uString* const*>(value->getValue()))->length != 0) return;
                key = emptyKinds251 + 5;
                break;
            default:
                return;
        }
    }
    auto& slot = defaults251_[2 * key + prop.isNillable()];
    if (!slot.is())
    {
        ref->markDefault251();
        slot = ref;
    }
    else if (slot->getLayer() == ref->getLayer())
        ref = slot;
}

void XcsParser::endElement(xmlreader::XmlReader const & reader) {'''),
         ('''                top.node->setDescription(desc);
            }
            if (elements_.empty())''',
          '''                top.node->setDescription(desc);
                if (!elements_.empty()) shareDefault251(top.node);
            }
            if (elements_.empty())'''))
    for name, anchors in [
            ('nodemap.hxx', ('own251(pos->second);', 'own251(ref);',
                            'ref = ref->clone(true);')),
            ('nodemap.cxx', ('own251(ref);', 'if (!elem.second->frozen251())')),
            ('node.cxx', ('SimpleReferenceObject(), staticType_(other.staticType_)',))]:
        text = (root/name).read_text()
        if not all(text.count(x) == 1 for x in anchors) or 'frozen251_(other.' in text:
            raise ValueError('review default detachment in '+name)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
