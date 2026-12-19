// Keep the public Draw entry points and open only the requested filter.
#include <sal/config.h>
#include <sdfilter.hxx>
#include <osl/module.hxx>
#include <com/sun/star/uno/DeploymentException.hpp>
#include <com/sun/star/uno/XComponentContext.hpp>

class SdrObject;

namespace {
void anchor251() {}

template<typename Fn> Fn resolve(const char* file, const char* symbol)
{
    osl::Module module;
    if (!module.loadRelative(anchor251, file, SAL_LOADMODULE_NOW))
        throw css::uno::DeploymentException(u"Cannot load Draw filter "_ustr
                                           + OUString::createFromAscii(file));
    auto function = reinterpret_cast<Fn>(module.getFunctionSymbol(symbol));
    if (!function)
        throw css::uno::DeploymentException(u"Missing Draw filter entry "_ustr
                                           + OUString::createFromAscii(symbol));
    // UNO instances and objects from the filter may outlive this call.
    module.release();
    return function;
}
}

bool ImportPPT(SdDrawDocument& document, SvStream& stream, SotStorage& storage, SfxMedium& medium)
{
    static auto const call = resolve<decltype(&ImportPPT)>("libsstpptin.so", "sst_ppt_import_v1");
    return call(document, stream, storage, medium);
}

bool ExportPPT(const std::vector<css::beans::PropertyValue>& data,
               const rtl::Reference<SotStorage>& storage,
               const css::uno::Reference<css::frame::XModel>& model,
               const css::uno::Reference<css::task::XStatusIndicator>& status,
               SvMemoryStream* basic, sal_uInt32 flags)
{
    static auto const call = resolve<decltype(&ExportPPT)>("libsstpptout.so", "sst_ppt_export_v1");
    return call(data, storage, model, status, basic, flags);
}

bool SaveVBA(SfxObjectShell& shell, SvMemoryStream*& data)
{
    static auto const call = resolve<decltype(&SaveVBA)>("libsstpptout.so", "sst_ppt_preserve_v1");
    return call(shell, data);
}

extern "C" SAL_DLLPUBLIC_EXPORT css::uno::XInterface*
css_comp_Impress_oox_PowerPointExport(css::uno::XComponentContext* context,
                                     const css::uno::Sequence<css::uno::Any>& arguments)
{
    static auto const call = resolve<decltype(&css_comp_Impress_oox_PowerPointExport)>(
        "libsstpptout.so", "sst_pptx_export_v1");
    return call(context, arguments);
}

extern "C" SAL_DLLPRIVATE void sst_read_shape_v1(SvStream& stream, SdrObject* shape)
{
    static auto const call = resolve<decltype(&sst_read_shape_v1)>(
        "libmsfilterlo.so", "_ZN15SvxMSDffManager11ReadObjTextER8SvStreamP9SdrObject");
    call(stream, shape);
}
