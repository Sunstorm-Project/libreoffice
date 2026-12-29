// SPDX-License-Identifier: MPL-2.0
// The outer node still supplies layer, identity, mandatory and finalized
// state. Only a complete property query needs the original inner markup.
static constexpr std::string_view packedHeader251 = "|sst251|";

static bool packedBody251(std::string_view& record)
{
    std::string_view body = record;
    while (!body.empty() && body.front()!='>') body.remove_prefix(1);
    if (body.empty() || !body.substr(1).starts_with(packedHeader251)) return false;
    if (!body.ends_with("|</node>")) badFields251();
    body.remove_prefix(1);
    body.remove_suffix(7);
    record = body;
    return true;
}

static xmlreader::Span unpackFields251(xmlreader::Span span, char (&buffer)[1024+13])
{
    std::string_view body(span.begin,span.length);
    if (!packedBody251(body)) return span;
    body.remove_prefix(packedHeader251.size());
    auto out = buffer;
    auto put = [&](std::string_view s) {
        if (s.size() > sizeof(buffer)-static_cast<size_t>(out-buffer)) badFields251();
        std::copy_n(s.data(),s.size(),out);
        out += s.size();
    };
    put("<node>");
    unsigned seen = 0;
    while (!body.empty()) {
        unsigned char raw = body.front();
        body.remove_prefix(1);
        char code = raw & ~32;
        if (code<'A' || code>'T') badFields251();
        // The final three tokens have an explicit separator or locale.
        char key = code=='R' ? 'H' : code=='S' ? 'L' : code=='T' ? 'N' : code;
        unsigned bit = 1u << (key-'A');
        if (seen & bit) badFields251();
        seen |= bit;
        put("<prop oor:name=\"");
        switch (code) {
// PROPERTY_NAMES
        default: badFields251();
        }
        if (raw!=code) {
            if (code>='R' || !body.starts_with('|')) badFields251();
            put("\"/>");
        } else {
            put("\"><value");
            if (code=='R') put(" oor:separator=\";\"");
            if (code=='S') put(" xml:lang=\"en-US\"");
            if (code=='T') put(" oor:separator=\",\"");
            put(">");
            size_t n = 0;
            while (n<body.size() && body[n]!='|') {
                char c = body[n++];
                if (c=='<' || c=='&' || c=='\t' || c=='\n' || c=='\r') badFields251();
            }
            if (n==body.size()) badFields251();
            put(body.substr(0,n));
            body.remove_prefix(n);
            put("</value></prop>");
        }
        body.remove_prefix(1);
    }
    if (!seen) badFields251();
    put("</node>");
    return xmlreader::Span(buffer,static_cast<sal_Int32>(out-buffer));
}
