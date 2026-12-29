// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <iostream>
#include <string>
#include <utility>
#include "reader.cxx"

namespace {
OUString field()
{
    std::string s;
    if (!std::getline(std::cin, s))
        std::abort();
    return OUString::fromUtf8(s);
}

void emit(const OUString& text)
{
    const auto bytes = text.toUtf8();
    std::cout << bytes.getLength() << ':';
    std::cout.write(bytes.getStr(), bytes.getLength());
}

struct Sink final : cppu::WeakImplHelper<XDocumentHandler>
{
    void SAL_CALL startDocument() override {}
    void SAL_CALL endDocument() override {}
    void SAL_CALL characters(const OUString&) override {}
    void SAL_CALL ignorableWhitespace(const OUString&) override {}
    void SAL_CALL processingInstruction(const OUString&,const OUString&) override {}
    void SAL_CALL setDocumentLocator(const Reference<XLocator>&) override {}
    void SAL_CALL startElement(const OUString& name, const Reference<XAttributeList>& list) override
    {
        std::cout << '+';
        emit(name);
        for (sal_Int16 i = 0; i < list->getLength(); ++i)
        {
            emit(list->getNameByIndex(i));
            emit(list->getValueByIndex(i));
        }
        std::cout << '\n';
    }
    void SAL_CALL endElement(const OUString& name) override
    {
        std::cout << '-';
        emit(name);
        std::cout << '\n';
    }
};
}

int main()
{
    Reference<XDocumentHandler> sink(new Sink);
    rtl::Reference<framework::SaxNamespaceFilter> reader;
    std::string op;
    while (std::getline(std::cin,op))
    {
        try
        {
            if (op=="document")
                reader = new framework::SaxNamespaceFilter(sink);
            else if (op=="end")
                reader->endElement(field());
            else
            {
                const auto name = field();
                rtl::Reference<comphelper::AttributeList> list = new comphelper::AttributeList;
                for (int i = std::stoi(op); i > 0; --i)
                {
                    auto key = field();
                    list->AddAttribute(key, field());
                }
                reader->startElement(name,list);
            }
        }
        catch (const SAXException& ex)
        {
            std::cout << '!';
            emit(ex.Message);
            std::cout << '\n';
        }
    }
    std::cerr << "namespace copies " << copies << " element expansions " << elements
              << " attribute expansions " << attributes << '\n';
}
