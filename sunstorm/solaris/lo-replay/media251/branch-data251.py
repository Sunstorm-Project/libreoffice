# SPDX-License-Identifier: MPL-2.0
"""Keep packaged XCU defaults on the original mapped component until first access."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']


def apply(root):
    edit(root, 'node.hxx',
         ('class NodeMap;', 'class NodeMap;\nstruct BranchData251;'),
         ('    bool frozen251_ : 1 = false;', '''    bool frozen251_ : 1 = false;
    bool branch251_ : 1 = false;
    void loadBranch251();
    friend class XcuParser;'''),
         ('return metadata_->wideLayer;', 'return metadata_->extra->wideLayer;'),
         ('        int wideLayer = 0;', '''        // Keep ordinary metadata at four words on SPARC. Only a wide
        // layer or a deferred subtree needs auxiliary storage.
        struct Extra {
            int wideLayer = 0;
            std::shared_ptr<BranchData251> branch;
        };
        std::unique_ptr<Extra> extra = {};
        Extra& ensureExtra() {
            if (!extra) extra = std::make_unique<Extra>();
            return *extra;
        }'''))
    edit(root, 'node.cxx',
         ('ensureMetadata().wideLayer', 'ensureMetadata().ensureExtra().wideLayer'),
         ('    if (layer_ != Wide251 && metadata_->finalized', '''    if (layer_ != Wide251 && metadata_->extra && !metadata_->extra->branch)
        metadata_->extra.reset();
    if (layer_ != Wide251 && !metadata_->extra && metadata_->finalized'''))
    edit(root, 'nodemap.hxx',
         ('        maImpl.swap(other.maImpl);', '''        exchange251(other);
    }
    void exchange251(NodeMap& other) noexcept {
        assert(!owner251 && !other.owner251);
        maImpl.swap(other.maImpl);'''))
    for kind in ('Group', 'Set'):
        anchor = 'NodeMap & '+kind+'Node::getMembers() {'
        edit(root, kind.lower()+'node.cxx',
             (anchor, anchor+'\n    if (branch251_) loadBranch251();'))
    edit(root, 'setnode.cxx',
         ('    return new SetNode(*this, keepTemplateName);',
          '''    if (branch251_) const_cast<SetNode*>(this)->loadBranch251();
    return new SetNode(*this, keepTemplateName);'''))
    edit(root, 'xmlreader/xmlreader.hxx',
         ('if (record.length >= 7 && std::string_view(record.begin, 7) == "<group ") {',
          '''if (record.length >= 7 && (std::string_view(record.begin, 7) == "<group "
            || std::string_view(record.begin, 6) == "<node ")) {'''),
         ('    SAL_DLLPRIVATE Span record251(sal_Int32 size)',
          '''    SAL_DLLPRIVATE Span record251(sal_Int32 size, bool nested = false)'''),
         ('''        for (size_t i = 0; i < body.size(); ++i) {
            if (body[i] != '<') continue;
            auto tag = body.substr(i);
            if (tag.starts_with("<node") || tag.starts_with("</node")
                || tag.starts_with("<!") || tag.starts_with("<?"))
                return {};
        }''',
          '''        int depth = 0;
        for (size_t i = 0; i < body.size(); ++i) {
            if (body[i] != '<') continue;
            auto tag = body.substr(i);
            if (nested && tag.starts_with("<node "))
                ++depth;
            else if (nested && tag.starts_with("</node>")) {
                if (!depth) return {};
                --depth;
            } else if (tag.starts_with("<node") || tag.starts_with("</node")
                       || tag.starts_with("<!") || tag.starts_with("<?"))
                return {};
        }
        if (depth) return {};'''))
    edit(root, 'xcuparser.hxx', ('    friend class GroupNode;', '    friend class GroupNode;\n    friend class Node;'))
    # handleGroupNode is the only registration point. The existing
    # record target path consumes the outer node without registering it.
    source = root/'xcuparser.cxx'
    s = source.read_text()
    start = s.index('void XcuParser::handleGroupNode(')
    end = s.index('void XcuParser::handleSetNode(', start)
    old = s[start:end]
    new = old
    for key, change in (
        ('    bool hasName = false;', '''    sal_Int32 size251 = 0;
    bool hasName = false;'''),
        ('        if (attrNsId == ParseManager::NAMESPACE_OOR && attrLn == "name") {',
         '''        if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE && attrLn == "sst-default251") {
            auto v = reader.getAttributeValue(true);
            if (size251 || v.length < 1 || v.length > 5)
                throw css::uno::RuntimeException(u"invalid component defaults"_ustr);
            for (sal_Int32 i = 0; i < v.length; ++i) {
                auto c = v.begin[i];
                if (c < '0' || c > '9' || (!i && c == '0'))
                    throw css::uno::RuntimeException(u"invalid component length"_ustr);
                size251 = size251 * 10 + c - '0';
            }
        } else if (attrNsId == ParseManager::NAMESPACE_OOR && attrLn == "name") {'''),
        ('    if (finalized) {', '''    if (size251) {
        if (!sourceFile251 || &sourceFile251->reader != &reader || trackPath_
            || state_.size() != 1 || !reader.getUrl().endsWith(".tree251")
            || op != OPERATION_MODIFY || finalized || child->branch251_)
            throw css::uno::RuntimeException(u"unexpected component defaults"_ustr);
        auto span = reader.record251(size251, true);
        if (!span.is())
            throw css::uno::RuntimeException(u"invalid component span"_ustr);
        auto request = std::make_shared<BranchData251>(BranchData251{
            sourceFile251, &data_, componentName_, span, valueParser_.getLayer()});
        child->ensureMetadata().ensureExtra().branch = std::move(request);
        child->branch251_ = true;
        state_.push(State::Ignore(true));
        return;
    }
    if (finalized) {''')):
        if new.count(key) != 1:
            raise ValueError(key)
        new = new.replace(key, change)
    edit(root, source.name, (old, new),
         ('namespace configmgr {', 'namespace configmgr {\n'+(here/'branch-data251.inc').read_text()))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
