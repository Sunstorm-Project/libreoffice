# SPDX-License-Identifier: MPL-2.0
"""Keep one pending record or one live member directory in each configuration group."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']


def apply(root):
    edit(root, 'groupnode.hxx',
         ('#include "recordsource251.hxx"', '#include "recordsource251.hxx"\n#include <new>\n#include <type_traits>\n#include <utility>'),
         ('''struct FilterPart251 {
    rtl::Reference<RecordSource251> source;
    xmlreader::Span span;
    int layer;
    std::unique_ptr<FilterPart251> next;
};
struct FilterRecord251 {
    Data* data;
    rtl::Reference<Node> schema;
    FilterPart251 first;
    bool loading;
    bool fields = false;
    css::uno::Sequence<css::uno::Any> standard = {};
};
''', (here/'record-context251.inc').read_text()),
         ('''    std::unique_ptr<FilterRecord251> record251_;
    NodeMap members_;''', '''    // Only unpublished groups can become pending. Once a directory is
    // exposed, adding or removing siblings cannot invalidate its address.
    GroupState251 state251_;
    FilterRecord251* pending251() noexcept { return state251_.deferred(); }
    NodeMap& directory251() noexcept { return state251_.directory(); }
    void defer251(rtl::Reference<RecordContext251> const& context,
                  xmlreader::Span span, bool indexed);
    void publish251(NodeMap& complete) noexcept;'''))
    edit(root, 'nodemap.hxx',
         ('NodeMap() { clearCache(); }', 'NodeMap() noexcept { clearCache(); }'),
         ('void take251(NodeMap& other) {', 'void take251(NodeMap& other) noexcept {'))
    edit(root, 'groupnode.cxx',
         ('#include <rtl/ref.hxx>', '#include <rtl/ref.hxx>\n#include <com/sun/star/uno/RuntimeException.hpp>'),
         ('''    if (record251_) const_cast<GroupNode*>(this)->loadRecord251();
    if (members_.owner251)
        const_cast<GroupNode*>(this)->loadFont251();''',
          '''    const_cast<GroupNode*>(this)->getMembers();'''),
         ('''    if (record251_) loadRecord251();
    if (members_.owner251) loadFont251();
    return members_;''',
          '''    if (pending251()) loadRecord251();
    auto& members = directory251();
    if (members.owner251) loadFont251();
    return members;'''),
         ('    other.members_.cloneInto(&members_);',
          '    const_cast<GroupNode&>(other).directory251().cloneInto(&directory251());'),
         ('GroupNode::~GroupNode() {}', '''void GroupNode::defer251(rtl::Reference<RecordContext251> const& context,
                         xmlreader::Span span, bool indexed) {
    if (pending251() || !directory251().empty() || directory251().owner251)
        throw css::uno::RuntimeException(u"unexpected deferred group contents"_ustr);
    state251_.defer(context, span, indexed);
}

void GroupNode::publish251(NodeMap& complete) noexcept {
    // All potentially throwing work, including obtaining the donor's
    // members, has finished. The original record survives any parse error.
    state251_.publish(complete);
}

GroupNode::~GroupNode() {}'''))
    edit(root, 'components.cxx',
         ('void GroupNode::deferFont251(Data* data, OUString const& url) {',
          '''void GroupNode::deferFont251(Data* data, OUString const& url) {
    if (pending251()) throw css::uno::RuntimeException(u"pending font group"_ustr);
    auto& members_ = directory251();'''),
         ('void GroupNode::loadFont251() {', '''void GroupNode::loadFont251() {
    // The layer parser probes every existing group before applying
    // an update. A pending schema or filter never owns a font URL.
    if (pending251()) return;
    auto& members_ = directory251();'''))
    for name, parser in [('xcsparser', 'XcsParser'), ('xcuparser', 'XcuParser')]:
        edit(root, name+'.hxx',
             ('#include "node.hxx"', '#include "node.hxx"\n#include "groupnode.hxx"'),
             ('class '+parser+': public Parser {',
              'class '+parser+': public Parser {\n'
              '    rtl::Reference<RecordContext251> context251_;'))
    edit(root, 'xcsparser.cxx',
         ('    if (part.next || !members_.empty() || members_.owner251)',
          '    if (part.next || part.context->schema.is())'),
         ('    members_.take251(group->getMembers());', '    publish251(group->getMembers());'),
         ('''    group->record251_.reset(new FilterRecord251{
        &data_, {}, {sourceFile251, span, valueParser_.getLayer(), {}}, false});''',
          '''    group->defer251(RecordContext251::bind(context251_, data_, {}, sourceFile251,
                       valueParser_.getLayer()), span, false);'''))
    edit(root, 'xcuparser.cxx',
         ('    if (!record251_ || !record251_->schema.is() || Node::staticized251()) return {};',
          '''    auto* pending = pending251();
    if (!pending || !pending->first.context->schema.is() || Node::staticized251()) return {};'''),
         ('    if (record251_->loading)', '    if (state251_.loading)'),
         ('    if (record251_->standard.hasElements())', '    if (pending->standard.hasElements())'),
         ('++record251_->data->discovery251.reuse;', '++pending->first.context->data->discovery251.reuse;'),
         ('''    if (!record251_) return {};
    return record251_->standard;''', '''    pending = pending251();
    if (!pending) return {};
    if (names.getLength() == 6 && state251_.fields && !state251_.scanned
        && pending->standard.hasElements()) {
        auto result = pending->standard;
        pending->standard = css::uno::Sequence<css::uno::Any>();
        state251_.scanned = true;
        return result;
    }
    return pending->standard;'''),
         ('''    if (!record251_) return;
    auto& record = *record251_;''', '''    auto* pending = pending251();
    if (!pending) return;
    auto& record = *pending;'''),
         ('            record251_.reset();\n', ''),
         ('    record251_.reset();\n', ''),
         ('        members_.take251(node->getMembers());','        publish251(node->getMembers());'),
         ('''        group->record251_.reset(new FilterRecord251{
            &data_, seed251_, {sourceFile251, span, layer, {}}, false, fields});''',
          '''        group->defer251(RecordContext251::bind(context251_, data_, seed251_,
                           sourceFile251, layer), span, fields);'''),
         ('auto& record = static_cast<GroupNode*>(i->second.get())->record251_;',
          '''auto& group = *static_cast<GroupNode*>(i->second.get());
    auto* record = group.pending251();
    group.state251_.scanned = false;
    auto& indexed = group.state251_.fields;'''),
         ('part->next.reset(new FilterPart251{sourceFile251, span, layer, {}});',
          '''part->next.reset(new FilterPart251{
        RecordContext251::bind(context251_, data_, {}, sourceFile251, layer), span, {}});'''))
    # Keep the expected access counts next to each substitution so that
    # additions to either parser require review before the source is rebuilt.
    replacements = [
        ('record.data', 'record.first.context->data', 3, 8),
        ('record.schema', 'record.first.context->schema', 0, 3),
        ('record.first.source', 'record.first.context->source', 0, 1),
        ('part.source', 'part.context->source', 3, 0),
        ('part.layer', 'part.context->layer', 2, 3),
        ('part->source', 'part->context->source', 0, 1),
        ('part->layer', 'part->context->layer', 0, 1),
        ('record.loading', 'state251_.loading', 0, 5),
        ('record.fields', 'state251_.fields', 0, 1),
        ('record->fields', 'indexed', 0, 4),
    ]
    for name in ('xcsparser.cxx', 'xcuparser.cxx'):
        path = root/name
        text = path.read_text()
        for a, b, xcs, xcu in replacements:
            count = xcs if name == 'xcsparser.cxx' else xcu
            if text.count(a) != count:
                raise ValueError('review '+a+' in '+name)
            text = text.replace(a, b)
        if 'record251_' in text:
            raise ValueError('unconverted record access in '+name)
        path.write_text(text)

    # The shared field plan requires the schema-owning record context.
    # Keep the earlier standalone field decoder independent of this stage.
    path = root/'xcuparser.cxx'
    text = path.read_text()
    start = text.index('    PropertyNode const* defaults[6];', text.index('static bool standardFields251('))
    end = text.index('    std::string_view xml(part.span.begin', start)
    if text[start:end].count('record.first.context->schema->getMembers()') != 1:
        raise ValueError('review field schema lifetime')
    edit(root, 'xcuparser.cxx',
         (text[start:end], """    auto const& part = record.first;
    auto& plan = part.context->fields;
    // discovery251 has checked the exact names and order. The two
    // projections differ in length and never share a template.
    if (!plan) {
        auto& schema = part.context->schema->getMembers();
        auto candidate = std::make_unique<RecordContext251::Fields>();
        candidate->count = keys.getLength();
        for (sal_Int32 i = 0; i < candidate->count; ++i) {
            auto node = schema.defaultField251(keys[i]);
            if (!node || node->kind() != Node::KIND_PROPERTY) return false;
            auto prop = static_cast<PropertyNode const*>(node);
            Type expected = candidate->count == 4
                ? (i == 3 ? TYPE_STRING_LIST : TYPE_STRING)
                : (i == 2 || i == 3 ? TYPE_STRING_LIST : i == 4 ? TYPE_BOOLEAN : TYPE_STRING);
            if (!prop->localValue251() || prop->getStaticType() != expected) return false;
            candidate->defaults[i] = prop;
        }
        plan = std::move(candidate);
    }
    if (plan->count != keys.getLength()) return false;
"""),
         ('auto prop = defaults[i];',
          'auto prop = static_cast<PropertyNode const*>(plan->defaults[i]);'))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
