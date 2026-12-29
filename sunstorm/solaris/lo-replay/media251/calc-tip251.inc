// SPDX-License-Identifier: MPL-2.0
// Desktop tips synthesize "=NAME()". When there is one exact ASCII
// name, category order cannot affect selection. Keep the full formula
// parser for expressions, non-ASCII tokens and competing spellings.
static bool simpleTip251(const OUString& call, OUStringBuffer& tip)
{
    if (call.getLength() <= 2 || !call.endsWith(u"()"))
        return false;
    const OUString key = call.copy(0,call.getLength()-2);
    for (sal_Int32 j=0; j<key.getLength(); ++j)
    {
        const auto c = key[j];
        if (!((c>='A' && c<='Z') || (c>='a' && c<='z')
              || (c>='0' && c<='9') || c=='.' || c=='_'))
            return false;
    }
    const auto* list = ScGlobal::GetStarCalcFunctionList();
    sal_uInt32 found = list->GetCount();
    for (sal_uInt32 i=0; i<list->GetCount(); ++i)
    {
        const auto* name = scName251(*list,i,nullptr);
        if (!name || !name->equalsIgnoreAsciiCase(key))
            continue;
        if (found != list->GetCount())
            return false;
        found = i;
    }
    if (found == list->GetCount())
        return true;
    const auto* desc = list->GetFunction(found);
    if (!desc->nCategory || desc->nCategory >= MAX_FUNCCAT)
        return true;
    desc->initArgumentInfo();
    tip.append(" : " + desc->getDescription());
    return true;
}
