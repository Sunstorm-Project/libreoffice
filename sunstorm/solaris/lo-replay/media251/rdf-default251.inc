// SPDX-License-Identifier: MPL-2.0
// Only a document type and membership of the two standard XML streams.
// Match the entire byte sequence. Every other graph belongs to the RDF importer.
namespace {
using Graph251 = DocumentMetadataAccess_Impl;
constexpr std::string_view header251 = R"xml(<?xml version="1.0" encoding="utf-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
)xml";
constexpr std::string_view content251 = R"xml(  <rdf:Description rdf:about="content.xml">
    <rdf:type rdf:resource="http://docs.oasis-open.org/ns/office/1.2/meta/odf#ContentFile"/>
  </rdf:Description>
  <rdf:Description rdf:about="">
    <ns0:hasPart xmlns:ns0="http://docs.oasis-open.org/ns/office/1.2/meta/pkg#" rdf:resource="content.xml"/>
  </rdf:Description>
)xml";
constexpr std::string_view styles251 = R"xml(  <rdf:Description rdf:about="styles.xml">
    <rdf:type rdf:resource="http://docs.oasis-open.org/ns/office/1.2/meta/odf#StylesFile"/>
  </rdf:Description>
  <rdf:Description rdf:about="">
    <ns0:hasPart xmlns:ns0="http://docs.oasis-open.org/ns/office/1.2/meta/pkg#" rdf:resource="styles.xml"/>
  </rdf:Description>
)xml";
constexpr std::string_view footer251 = R"xml(  <rdf:Description rdf:about="">
    <rdf:type rdf:resource="http://docs.oasis-open.org/ns/office/1.2/meta/pkg#Document"/>
  </rdf:Description>
</rdf:RDF>
)xml";

constexpr sal_Int32 size251(unsigned mask)
{
    return header251.size() + footer251.size()
        + (mask & Graph251::Content ? content251.size() : 0)
        + (mask & Graph251::Styles ? styles251.size() : 0);
}

uno::Sequence<sal_Int8> encode251(unsigned mask)
{
    uno::Sequence<sal_Int8> bytes(size251(mask));
    auto p = bytes.getArray();
    auto append = [&p](std::string_view part) {
        std::memcpy(p, part.data(), part.size());
        p += part.size();
    };
    append(header251);
    if (mask & Graph251::Content)
        append(content251);
    if (mask & Graph251::Styles)
        append(styles251);
    append(footer251);
    return bytes;
}

unsigned readDefault251(uno::Reference<io::XInputStream>& input)
{
    // OInputCompStream exposes Size, but ordinary package reads cannot seek.
    // Avoid copying an arbitrary document into a temporary seekable stream.
    const uno::Reference<beans::XPropertySet> props(input, uno::UNO_QUERY);
    if (!props.is())
        return 0;
    sal_Int64 n = 0;
    try {
        if (!(props->getPropertyValue(u"Size"_ustr) >>= n))
            return 0;
    } catch (const beans::UnknownPropertyException&) {
        return 0;
    }
    for (unsigned mask = Graph251::Pending; mask < Graph251::Building; mask += 2) {
        if (n != size251(mask))
            continue;
        uno::Sequence<sal_Int8> bytes;
        // Require EOF. Never parse a prefix of an inconsistent package.
        if (input->readBytes(bytes, size251(mask) + 1) != n || bytes.getLength() != n)
            throw io::IOException();
        if (bytes == encode251(mask))
            return mask;
        // A different graph with exactly this length still needs the full
        // importer. Reuse the complete sequence, including embedded zeroes.
        input = new comphelper::SequenceInputStream(bytes);
        break;
    }
    return 0;
}
}
