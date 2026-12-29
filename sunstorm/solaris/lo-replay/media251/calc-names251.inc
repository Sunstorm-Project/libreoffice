// SPDX-License-Identifier: MPL-2.0
// Like ScGlobal's function lists, these are confined to the application
// thread. Keep the public list layout and its inline GetCount unchanged.
namespace {
struct Builtins251
{
    struct Slot
    {
        const ScFuncDescCore* row;
        OUString name;
        std::unique_ptr<ScFuncDesc> descriptor;
    };
    const ScFunctionList* owner;
    std::vector<Slot> slots;
    Builtins251* next = nullptr;
    static Builtins251* head;

    explicit Builtins251(const ScFunctionList* list) : owner(list)
    {
        slots.reserve(std::size(functionTable251()));
    }

    static Builtins251*& link(const ScFunctionList* list)
    {
        auto** node = &head;
        while (*node && (*node)->owner != list)
            node = &(*node)->next;
        return *node;
    }

    static void retire(const ScFunctionList* list)
    {
        auto& node = link(list);
        if (node)
        {
            auto* old = node;
            node = old->next;
            delete old;
        }
    }

    const ScFuncDesc* get(sal_uInt32 index)
    {
        auto& slot = slots.at(index);
        if (!slot.descriptor)
        {
            auto desc = std::make_unique<ScFuncDesc>();
            bool suppressed = false;
            ScFuncRes(*slot.row,desc.get(),suppressed,&slot.name);
            if (suppressed)
                throw std::logic_error("unexpected suppressed Calc function");
            desc->nFIndex = slot.row->nOpCode;
            slot.descriptor = std::move(desc);
        }
        return slot.descriptor.get();
    }
};
Builtins251* Builtins251::head = nullptr;
}

// Name requests include alphabet construction, suggestions and recent
// functions. Preserve live updates to add-ins and completed descriptors.
__attribute__((visibility("hidden")))
const OUString* scName251(const ScFunctionList& list, sal_uInt32 index, sal_uInt16* id)
{
    auto* names = Builtins251::link(&list);
    if (names && index < names->slots.size())
    {
        const auto& slot = names->slots[index];
        if (!slot.descriptor)
        {
            if (id)
                *id = slot.row->nOpCode;
            return &slot.name;
        }
    }
    const auto* desc = list.GetFunction(index);
    if (id && desc)
        *id = desc->nFIndex;
    return desc && desc->mxFuncName ? &*desc->mxFuncName : nullptr;
}
