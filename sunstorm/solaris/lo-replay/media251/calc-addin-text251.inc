// SPDX-License-Identifier: MPL-2.0
// The list assigns a slot to every UNO method (including rejected ones).
// Resolve the same slot on demand and check the name before using it.
// There is no borrowed pointer into the list across a locale reset.
static void addInText251(const ScFuncDesc& desc)
{
    const auto& legacy = *ScGlobal::GetLegacyFuncCollection();
    const sal_Int32 first = ocLastOpcodeId + 1 + std::distance(legacy.begin(), legacy.end());
    const sal_Int32 index = desc.nFIndex - first;
    if (index < 0)
        return;
    auto* collection = ScGlobal::GetAddInCollection();
    if (index >= collection->GetFuncCount())
        throw std::logic_error("missing Calc add-in slot");
    const auto* data = collection->GetFuncData(index);
    if (!data || !data->deferText251
        || (*desc.mxFuncName != data->GetUpperEnglish() && *desc.mxFuncName != data->GetUpperLocal()))
        throw std::logic_error("changed Calc add-in slot");

    data->resolve251();
    if (!data->GetFunction().is())
        throw std::logic_error("missing Calc add-in method");
    css::uno::Reference<css::sheet::XAddIn> provider;
    if (!(data->GetObject() >>= provider) || !provider.is())
        throw std::logic_error("missing Calc add-in provider");
    const OUString method = data->GetFunction()->getName();
    const sal_Int32 count = data->GetArgumentCount();
    const sal_Int32 caller = data->GetCallerPos();
    const auto* args = data->GetArguments();
    const bool repeat = count && args[count - 1].eType == SC_ADDINARG_VARARGS;
    if (count + (repeat ? VAR_ARGS - 1 : 0) != desc.nArgCount)
        throw std::logic_error("changed Calc add-in arity");

    // Match the upstream per-field exception handling. Publish only a
    // complete result. Do not hold references into provider-owned storage.
    OUString description;
    try { description = provider->getFunctionDescription(method); }
    catch (const css::uno::Exception&) { description = "###"; }
    if (description.isEmpty())
        description = data->GetLocalName();
    std::vector<OUString> names(count), descriptions(count);
    for (sal_Int32 i = 0; i != count; ++i)
    {
        const sal_Int32 pos = i + (caller >= 0 && i >= caller);
        try { names[i] = provider->getDisplayArgumentName(method, pos); }
        catch (const css::uno::Exception&) { names[i] = "###"; }
        if (names[i].isEmpty())
            names[i] = "arg" + OUString::number(i + 1);
        try { descriptions[i] = provider->getArgumentDescription(method, pos); }
        catch (const css::uno::Exception&) { descriptions[i] = "###"; }
    }
    auto& target = const_cast<ScFuncDesc&>(desc);
    target.maDefArgNames.swap(names);
    target.maDefArgDescs.swap(descriptions);
    target.mxFuncDesc = std::move(description);
}
