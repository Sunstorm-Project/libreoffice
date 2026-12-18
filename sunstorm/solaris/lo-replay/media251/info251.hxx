// Synchronous, plain information notices with a single OK button only.
#include <vcl/sysdata.hxx>
#include <vcl/weld/Window.hxx>
#include <osl/thread.h>
#include <dlfcn.h>
#include <cstdlib>
static bool info251(weld::Window* parent, const OUString& text)
{
    if (!std::getenv("SST251_MOTIF") || !parent || text.isEmpty())
        return false;
    const auto encoding = osl_getThreadTextEncoding();
    auto message = OUStringToOString(text, encoding);
    if (message.indexOf(char(0)) >= 0 || OStringToOUString(message, encoding) != text)
        return false;
    using Show = int (*)(unsigned long, const char*);
    static void* plugin = dlopen("libvclplug_genlo.so", RTLD_LAZY);
    static Show show = plugin ? reinterpret_cast<Show>(dlsym(plugin, "sst251_information")) : nullptr;
    return show && show(parent->get_system_data().GetWindowHandle(nullptr), message.getStr());
}
