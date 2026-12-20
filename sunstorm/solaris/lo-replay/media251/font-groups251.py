"""Keep DefaultFonts locale names enumerable and load each property group on demand."""
from pathlib import Path
import sys


def patch(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError((path, old))
    path.write_text(text.replace(old, new))


def apply(src):
    patch(src/'groupnode.hxx', '    bool isExtensible()', '''    void deferFont251(Data* data, OUString const& url);
    void loadFont251();

    bool isExtensible()''')
    group = src/'groupnode.cxx'
    patch(group, '    return new GroupNode(*this, keepTemplateName);',
          '''    if (members_.owner251)
        const_cast<GroupNode*>(this)->loadFont251();
    return new GroupNode(*this, keepTemplateName);''')
    patch(group, '    return members_;', '''    if (members_.owner251) loadFont251();
    return members_;''')
    components = src/'components.cxx'
    patch(components, '#include "setnode.hxx"', '#include "setnode.hxx"\n#include "groupnode.hxx"')
    patch(components, 'void SetNode::deferKeys251', r'''// Only the root component map normally has an owner. A dormant font
// group holds Data here until first access. Detach before exposing the map.
// Group nodes have no external property, so the existing optional descriptor
// can store this URL without growing any node.
void GroupNode::deferFont251(Data* data, OUString const& url) {
    if (!data || members_.owner251 || hasDescriptor() || !members_.empty())
        throw css::uno::RuntimeException("unexpected default font group " + url);
    setDescriptor(url);
    members_.owner251 = data;
}

void GroupNode::loadFont251() {
    Data* data = members_.owner251;
    if (!data) return;
    OUString url = externalDescriptor();
    members_.owner251 = nullptr;
    try {
        if (std::getenv("SST251_UI_TRACE"))
            std::fprintf(stderr, "font251 %s\n", OUStringToOString(url, RTL_TEXTENCODING_UTF8).getStr());
        parseXcuFile(url, getLayer(), *data, nullptr, nullptr, nullptr);
        if (members_.empty())
            throw css::uno::RuntimeException("empty default font group " + url);
        clearDescriptor();
    } catch (...) {
        // Only a previously empty group gets a descriptor. Drop partial
        // properties before allowing another access after a parser error.
        while (!members_.empty()) members_.erase(members_.begin());
        members_.owner251 = data;
        throw;
    }
}

void SetNode::deferKeys251''')
    patch(components, 'if (st.getFileName()=="org.openoffice.VCL.DefaultFonts.set251") {',
          '''if (st.getFileName()=="org.openoffice.VCL.DefaultFonts.set251")
                throw css::uno::RuntimeException(u"expected DefaultFonts index"_ustr);
            else if (st.getFileName()=="org.openoffice.VCL.DefaultFonts.font251") {''')
    call = '        parseXcuFile(request->url,request->layer,*request->data,nullptr,nullptr,nullptr);'
    patch(components, call, call + '''
        if (request->url.endsWith(".font251")) {
            if (members_.empty())
                throw css::uno::RuntimeException("empty font index " + request->url);
            for (auto const& [locale, child] : members_) {
                if (child->kind() != Node::KIND_GROUP || locale.isEmpty()
                    || locale.indexOf('/') >= 0 || locale.indexOf('.') >= 0)
                    throw css::uno::RuntimeException("invalid font locale " + locale);
                auto* group = static_cast<GroupNode*>(child.get());
                group->deferFont251(request->data, request->url + "." + locale);
                if (std::getenv("SST251_EAGER_KEYS")) group->loadFont251();
            }
        }''')
    # Apply lower-layer data before any higher layer can lock, remove or
    # modify a placeholder. During its own parse the owner is already null.
    patch(src/'xcuparser.cxx', '''    NodeMap & members = set->getMembers();
    NodeMap::iterator i(members.find(name));
    if (i != members.end()) {''', '''    NodeMap & members = set->getMembers();
    NodeMap::iterator i(members.find(name));
    if (i != members.end()) {
        if (i->second->kind() == Node::KIND_GROUP)
            static_cast<GroupNode*>(i->second.get())->loadFont251();''')


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
