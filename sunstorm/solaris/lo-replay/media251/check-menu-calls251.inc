// SPDX-License-Identifier: MPL-2.0
// Record the VCL calls made by the real FillMenu code without requiring X.
using css::frame::XDispatchProvider;
using css::lang::IndexOutOfBoundsException;
using css::uno::Sequence;
using css::beans::PropertyValue;
namespace beans = css::beans;
enum class MenuItemBits : unsigned { ICON = 1, TEXT = 2, RADIOCHECK = 4 };
MenuItemBits& operator|=(MenuItemBits& a, MenuItemBits b)
{
    return a = MenuItemBits(unsigned(a) | unsigned(b));
}
struct Menu;
template<typename T> struct VclPtr
{
    std::shared_ptr<T> data;
    static VclPtr Create() { return { std::make_shared<T>() }; }
    T* operator->() const { return data.get(); }
    operator T*() const { return data.get(); }
};
using PopupMenu = Menu;
struct Menu
{
    struct Entry
    {
        sal_uInt16 id;
        OUString label, command, module;
        MenuItemBits bits{};
        VclPtr<Menu> child;
    };
    OUString help;
    std::vector<Entry> entries;
    std::size_t GetItemCount() const { return entries.size(); }
    Entry& at(sal_uInt16 id) { assert(entries.back().id == id); return entries.back(); }
    void InsertItem(sal_uInt16 id, const OUString& label) { entries.push_back({id, label}); }
    void InsertSeparator() { entries.emplace_back(); }
    void SetItemCommand(sal_uInt16 id, const OUString& cmd) { at(id).command = cmd; }
    MenuItemBits GetItemBits(sal_uInt16 id) { return at(id).bits; }
    void SetItemBits(sal_uInt16 id, MenuItemBits bits) { at(id).bits = bits; }
    void SetPopupMenu(sal_uInt16 id, const VclPtr<Menu>& child) { at(id).child = child; }
    void SetHelpId(const OUString& cmd) { help = cmd; }
    void SetHelpCommand(sal_uInt16 id, const OUString& cmd) { at(id).module = cmd; }
    void HideItem(sal_uInt16) { assert(false); }
    void EnableItem(sal_uInt16, bool) { assert(false); }
    void SetUserValue(sal_uInt16, void*, int) { assert(false); }
    void compare(const Menu& other) const
    {
        assert(help == other.help && entries.size() == other.entries.size());
        std::size_t i = 0;
        for (const auto& a : entries)
        {
            const auto& b = other.entries[i++];
            assert(a.id == b.id && a.label == b.label && a.command == b.command);
            assert(a.module == b.module && a.bits == b.bits);
            assert(bool(a.child.data) == bool(b.child.data));
            if (a.child.data)
                a.child->compare(*b.child);
        }
    }
};
struct MenuAttributes
{
    static void* CreateAttribute(const Reference<XDispatchProvider>&) { assert(false); return nullptr; }
    static constexpr int ReleaseAttribute = 0;
};
