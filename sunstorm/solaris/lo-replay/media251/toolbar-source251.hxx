// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <com/sun/star/frame/XFrame.hpp>
#include <com/sun/star/uno/Any.hxx>
#include <rtl/ustring.hxx>
#include <vector>
#include <memory>

// Private interface of the matching core and Motif plugin. No document
// pointers or command listeners survive a toolbar activation.
using ToolbarFrame251=css::uno::Reference<css::frame::XFrame>;
struct LineCatalog251 {
    enum class Kind { Dash, Start, End, Classification, Media, Depth, Spacing, Undo, Redo, Underline, Bullets, Characters, Enabled } kind;
    std::vector<OUString> names;
    OUString selected;
    css::uno::Any value,cap;
};
using EntryAction251=bool(*)(void*,const char*,const char*,unsigned);
using ToolbarSource251=ToolbarFrame251(*)(void*,LineCatalog251*);

// One native gadget per visible occurrence. The core owns the listeners
// and drops them when the panel releases its subscription.
using FieldState251=void(*)(void*,int,const char*);
struct ToolState251 { const char* command; void* gadget; FieldState251 field=nullptr; };
using PaintState251=void(*)(void*,int,int);
struct ToolbarSubscription251 {
    virtual ~ToolbarSubscription251()=default;
    virtual bool bound() const=0;
};
using ListenTools251=std::unique_ptr<ToolbarSubscription251>(*)(void*,const std::vector<ToolState251>&,PaintState251);
