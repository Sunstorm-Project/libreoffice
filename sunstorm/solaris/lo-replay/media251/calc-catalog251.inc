// SPDX-License-Identifier: MPL-2.0
// One factory reference per service. The collection owns its records.
// No service objects or method references survive collection reset.
struct ScAddInProvider251
{
    uno::Reference<lang::XSingleComponentFactory> factory;
    OUString service;
    uno::Any object;
    uno::Sequence<uno::Reference<reflection::XIdlMethod>> methods;
    sal_Int32 slots = 0;
    bool resolving = false;
};

bool ScUnoAddInCollection::catalog251(const uno::Reference<lang::XSingleComponentFactory>& factory)
{
    if (Application::GetSettings().GetUILanguageTag().getLanguageType() != LANGUAGE_ENGLISH_US)
        return false;
    const uno::Reference<lang::XServiceInfo> info(factory, uno::UNO_QUERY);
    if (!info.is())
        return false;
    const OUString impl = info->getImplementationName();
    static constexpr struct Row
    {
        char method[18], label[22], category[13];
        unsigned char count;
        bool caller;
        unsigned char args[13];
    } rows[] = {
        // ROWS
    };
    auto install = [&](const OUString& service, int start, int count, int first, int slots)
    {
        auto provider = std::make_shared<ScAddInProvider251>();
        provider->factory = factory;
        provider->service = service;
        provider->slots = slots;
        ScUnoAddInHelpIdGenerator help(service);
        const sal_Int32 base = nFuncCount;
        append251(slots);
        for (int i = 0; i < count; ++i)
        {
            const auto& row = rows[start + i];
            OUString method = OUString::createFromAscii(row.method);
            OUString local = OUString::createFromAscii(row.label);
            ScAddInArgDesc args[13];
            for (int j = 0; j < row.count; ++j)
            {
                auto type = static_cast<ScAddInArgumentType>(row.args[j]);
                args[j].eType = type;
                args[j].bOptional = type == SC_ADDINARG_VALUE_OR_ARRAY || type == SC_ADDINARG_VARARGS;
            }
            auto& data = ppFuncData[base + first + i];
            data.reset(new ScUnoAddInFuncData(service + "." + method, local, {},
                lcl_GetCategory(OUString::createFromAscii(row.category)), help.GetHelpId(method),
                {}, {}, row.count, args, row.caller ? 0 : SC_CALLERPOS_NONE));
            data->deferText251 = true;
            data->provider251 = provider;
            data->slot251 = first + i;
            data->alias251 = start + i;
            data->SetEnglishName(local);
            pExactHashMap->emplace(data->GetOriginalName(), data.get());
            pNameHashMap->emplace(data->GetUpperName(), data.get());
            pLocalHashMap->emplace(data->GetUpperLocal(), data.get());
            pEnglishHashMap->emplace(data->GetUpperEnglish(), data.get());
        }
        return true;
    };
    // SERVICES
    return false;
}

// Workbook import can ask for every compatibility name. Keep those
// lookups independent of function bodies and UNO introspection.
void ScUnoAddInFuncData::aliases251() const
{
    static constexpr struct { char de[17], en[17]; } names[] = {
        // ALIASES
    };
    const auto& row = names[alias251];
    std::vector<LocalizedName> result;
    if (row.de[0])
        result.emplace_back(u"de-DE"_ustr, OUString::fromUtf8(row.de));
    result.emplace_back(u"en-US"_ustr, OUString::fromUtf8(row.en));
    maCompNames.swap(result);
    bCompInitialized = true;
}

// The metadata and invocation paths share the enumerated factory.
// Never publish a provider until identity and locale setup succeed.
struct ScAddInBinding251
{
    ScAddInProvider251& provider;
    const OUString& name;
    void require(bool ok) const
    {
        if (!ok)
            throw uno::RuntimeException(u"Invalid Calc add-in provider for "_ustr + name);
    }
    ScAddInBinding251(ScAddInProvider251& p, const OUString& key)
        : provider(p), name(key)
    {
        require(!p.resolving);
        p.resolving = true;
    }
    ~ScAddInBinding251() { provider.resolving = false; }
    void prepare() const
    {
        auto& p = provider;
        if (p.object.hasValue())
            return;
        auto object = p.factory->createInstanceWithContext(comphelper::getProcessComponentContext());
        uno::Reference<sheet::XAddIn> addIn(object, uno::UNO_QUERY_THROW);
        uno::Reference<lang::XServiceName> service(object, uno::UNO_QUERY_THROW);
        uno::Reference<lang::XServiceInfo> info(object, uno::UNO_QUERY_THROW);
        require(service->getServiceName() == p.service && info->getImplementationName() == p.service + "Impl");
        addIn->setLocale(LanguageTag(LANGUAGE_ENGLISH_US).getLocale());
        p.object <<= addIn;
    }
};

// The sealed catalog already has the provider's exact IDL spelling.
// Tooltips need XAddIn text, never an invocable method. Runtime-discovered
// functions and previously bound methods keep their own object and name.
const uno::Any& ScUnoAddInFuncData::help251(OUString& method) const
{
    if (xFunction.is())
    {
        method = xFunction->getName();
        return aObject;
    }
    if (!provider251)
        throw std::logic_error("missing Calc add-in method");
    ScAddInBinding251 binding(*provider251, aOriginalName);
    binding.prepare();
    method = aOriginalName.copy(provider251->service.getLength() + 1);
    return provider251->object;
}

// Execution always validates the live method, even after a successful tip.
void ScUnoAddInFuncData::resolve251() const
{
    if (!provider251 || xFunction.is())
        return;
    auto& p = *provider251;
    ScAddInBinding251 binding(p, aOriginalName);
    binding.prepare();
    if (!p.methods.hasElements())
    {
        auto access = beans::theIntrospection::get(comphelper::getProcessComponentContext())->inspect(p.object);
        binding.require(access.is());
        auto methods = access->getMethods(beans::MethodConcept::ALL);
        binding.require(methods.getLength() == p.slots);
        p.methods = std::move(methods);
    }
    binding.require(slot251 < p.methods.getLength());
    const auto& method = p.methods.getConstArray()[slot251];
    binding.require(method.is() && p.service + "." + method->getName() == aOriginalName
            && lcl_ValidReturnType(method->getReturnType()));
    const auto params = method->getParameterInfos();
    binding.require(params.getLength() == nArgCount + (nCallerPos >= 0));
    sal_Int32 pos = 0;
    for (sal_Int32 i = 0; i < params.getLength(); ++i)
    {
        const auto& arg = params[i];
        const auto expected = i == nCallerPos ? SC_ADDINARG_CALLER : pArgDescs[pos++].eType;
        binding.require(arg.aMode == reflection::ParamMode_IN && lcl_GetArgType(arg.aType) == expected);
    }
    const_cast<ScUnoAddInFuncData*>(this)->SetFunction(method, p.object);
}
