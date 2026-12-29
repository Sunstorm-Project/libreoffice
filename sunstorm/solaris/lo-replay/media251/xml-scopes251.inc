    // Bind declarations before expanding any ordinary attributes, including
    // attributes that precede the declaration which supplies their prefix.
    auto& stack = m_aNamespaceStack;
    const sal_Int16 length = xAttribs->getLength();
    std::optional<Scope> declared;
    for (sal_Int16 i = 0; i < length; ++i)
    {
        const OUString name = xAttribs->getNameByIndex(i);
        if (!name.startsWith("xmlns"))
            continue;
        if (!declared)
        {
            declared.emplace();
            if (!stack.empty())
                declared->bindings = stack.back().bindings;
        }
        declared->bindings.addNamespace(name, xAttribs->getValueByIndex(i));
    }
    if (declared)
        stack.push_back(std::move(*declared));
    else
    {
        if (stack.empty())
            stack.emplace_back();
        else
            ++stack.back().depth;
    }

    rtl::Reference<::comphelper::AttributeList> list = new ::comphelper::AttributeList();
    OUString element;
    try
    {
        auto& scope = stack.back();
        for (sal_Int16 i = 0; i < length; ++i)
        {
            const OUString name = xAttribs->getNameByIndex(i);
            if (declared && name.startsWith("xmlns"))
                continue;
            const OUString value = xAttribs->getValueByIndex(i);
            list->AddAttribute(scope.expand(name, true), value);
        }
        element = scope.expand(rName, false);
    }
    catch (SAXException& e)
    {
        e.Message = getErrorLineString() + e.Message;
        throw;
    }
    xDocumentHandler->startElement(element, list);
}

void SAL_CALL SaxNamespaceFilter::endElement(const OUString& aName)
{
    auto& stack = m_aNamespaceStack;
    OUString element;
    try
    {
        element = stack.back().expand(aName, false);
    }
    catch (SAXException& e)
    {
        e.Message = getErrorLineString() + e.Message;
        throw;
    }
    xDocumentHandler->endElement(element);
    if (--stack.back().depth == 0)
        stack.pop_back();
}
