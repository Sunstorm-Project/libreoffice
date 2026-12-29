// SPDX-License-Identifier: MPL-2.0
static constexpr std::u16string_view controllerType251 =
    u"org.openoffice.Office.UI.Controller:ControllerType";

// Reject malformed records before publishing any part of the set.
// Only Module can be explicitly empty. Value can inherit its default.
static void validateController251(xmlreader::Span span)
{
    std::string_view body(span.begin,span.length);
    if (!packedBody251(body) || body.size()>768) badFields251();
    body.remove_prefix(packedHeader251.size());
    for (char code='U'; code<='X'; ++code) {
        if (body.empty() && code=='X') return;
        if (!body.starts_with(code)) badFields251();
        body.remove_prefix(1);
        size_t n=0;
        while (n<body.size() && body[n]!='|') {
            auto c=body[n++];
            if (c<' ' || c>'~' || c=='<' || c=='>' || c=='&') badFields251();
        }
        if (n==body.size() || (!n && code!='V')) badFields251();
        body.remove_prefix(n+1);
    }
    if (!body.empty()) badFields251();
}

bool GroupNode::readController251(OUString const& key, css::uno::Any& value)
{
    auto* pending=pending251();
    if (!pending || templateName_!=controllerType251 || state251_.loading
        || Node::staticized251() || pending->first.next) return false;
    auto const& part=pending->first;
    if (!part.context->schema.is()) return false;
    char code;
    if (key==u"Command") code='U';
    else if (key==u"Module") code='V';
    else if (key==u"Controller") code='W';
    else if (key==u"Value") code='X';
    else return false;
    auto node=part.context->schema->getMembers().defaultField251(key);
    if (!node || node->kind()!=Node::KIND_PROPERTY) return false;
    auto prop=static_cast<PropertyNode const*>(node);
    if (prop->getStaticType()!=TYPE_STRING || !prop->localValue251()) return false;
    std::string_view body(part.span.begin,part.span.length);
    if (!packedBody251(body)) badFields251();
    body.remove_prefix(packedHeader251.size());
    auto layer=part.context->layer;
    if (prop->getLayer()<=layer &&
        (prop->getFinalized()==Data::NO_LAYER || prop->getFinalized()>layer)) {
        while (!body.empty()) {
            size_t end=1;
            while (end<body.size() && body[end]!='|') ++end;
            if (end==body.size()) badFields251();
            if (body.front()==code) {
                value <<= xmlreader::Span(body.data()+1,static_cast<sal_Int32>(end-1)).convertFromUtf8();
                return true;
            }
            body.remove_prefix(end+1);
        }
    }
    value=*prop->localValue251();
    return true;
}
