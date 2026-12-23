# SPDX-License-Identifier: MPL-2.0
"""Reuse immutable schema defaults before allocating packed properties."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']


def apply(root):
    # The classifier below is moved, with its original type checks intact.
    if sha256((root/'xcsparser.cxx').read_bytes()).hexdigest() != (
            '8bfe2c670b36b3db2fa8837d5e17541ced50633fb83f91ccca39f819cace8085'):
        raise ValueError('review schema default classification before adapting')

    edit(root, 'nodemap.hxx', ('    friend class Node;', '''    friend class Node;
    friend class XcuParser;
private:
    void freezeSnapshot251();
public:'''))
    edit(root, 'xcuparser.hxx', ('    rtl::Reference<Node> source251_, seed251_;',
         '''    rtl::Reference<Node> source251_, seed251_;
    void snapshot251(rtl::Reference<Node> const& tmpl);'''))
    edit(root, 'xcuparser.cxx',
         ('rtl::Reference<Node> XcuParser::instantiate251', '''// Only called on an unpublished clone. Normal cursors detach shared
// defaults for writes. Here an already frozen field needs no work.
void NodeMap::freezeSnapshot251()
{
    if (owner251) ensure251(nullptr);
    for (auto const& entry : maImpl)
        if (!entry.second->frozen251() && entry.second->kind() == Node::KIND_PROPERTY)
            entry.second->markDefault251();
}

void XcuParser::snapshot251(rtl::Reference<Node> const& tmpl)
{
    auto snapshot = tmpl->clone(true);
    if (!Node::staticized251())
        snapshot->getMembers().freezeSnapshot251();
    seed251_ = std::move(snapshot);
    source251_ = tmpl;
}

rtl::Reference<Node> XcuParser::instantiate251'''),
         ('''        auto snapshot = tmpl->clone(true);
        for (auto const& entry : snapshot->getMembers())
            if (entry.second->kind() == Node::KIND_PROPERTY)
                entry.second->markDefault251();
        seed251_ = snapshot;
        source251_ = tmpl;''', '        snapshot251(tmpl);'),
         ('''        if (source251_ != tmpl) {
            seed251_ = tmpl->clone(true);
            if (!Node::staticized251())
                for (auto const& entry : seed251_->getMembers())
                    if (entry.second->kind() == Node::KIND_PROPERTY)
                        entry.second->markDefault251();
            source251_ = tmpl;
        }''', '''        if (source251_ != tmpl)
            snapshot251(tmpl);'''))
    edit(root, 'xcsparser.hxx', ('    void shareDefault251(rtl::Reference<Node>& ref);',
         '''    void shareDefault251(rtl::Reference<Node>& ref);
    rtl::Reference<Node>* slot251(unsigned key, bool nillable, int layer,
                                  css::uno::Any const& value);'''))
    path = root/'xcsparser.cxx'
    source = path.read_text()
    begin = source.index('    unsigned key = prop.getStaticType();')
    end = source.index('void XcsParser::endElement', begin)
    old = source[begin:end]
    kinds = old[old.index('    if (key >= emptyKinds251)'):old.index('    auto index = 2 * key')]
    kinds = kinds.replace('return;', 'return nullptr;').replace('value->', 'value.')
    edit(root, 'xcsparser.cxx', (old, '''    auto slot = slot251(prop.getStaticType(), prop.isNillable(), ref->getLayer(), *value);
    if (!slot) return;
    if (slot->is())
        ref = *slot;
    else {
        ref->markDefault251();
        *slot = ref;
    }
}

// An empty slot belongs only to this parser. Publication into Data
// still occurs after successful parsing of the complete schema branch.
rtl::Reference<Node>* XcsParser::slot251(unsigned key, bool nillable, int layer,
                                        css::uno::Any const& value)
{
''' + kinds + '''    auto index = 2 * key + nillable;
    auto& shared = data_.schemaDefaults251[index];
    if (shared.is() && shared->getLayer() == layer)
        return &shared;
    auto& slot = defaults251_[index];
    return !slot.is() || slot->getLayer() == layer ? &slot : nullptr;
}

'''), ('''        rtl::Reference<Node> node(new PropertyNode(
            valueParser_.getLayer(), kind, nillable, std::move(value), false));
        shareDefault251(node);''', '''        const int layer = valueParser_.getLayer();
        auto slot = Node::staticized251() ? nullptr : slot251(kind, nillable, layer, value);
        rtl::Reference<Node> node;
        if (slot && slot->is())
            node = *slot;
        else {
            node = new PropertyNode(layer, kind, nillable, std::move(value), false);
            if (slot) {
                node->markDefault251();
                *slot = node;
            }
        }'''))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
