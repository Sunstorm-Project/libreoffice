#include <com/sun/star/uno/DeploymentException.hpp>
#include <cstring>
#include <osl/file.hxx>
#include <stylehelper.hxx>
#include <scitems.hxx>
#include <editeng/postitem.hxx>
#include <editeng/wghtitem.hxx>
#include <editeng/colritem.hxx>
#include <editeng/brushitem.hxx>
#include <editeng/udlnitem.hxx>
#include <editeng/boxitem.hxx>
#include <editeng/borderline.hxx>
#include <editeng/fhgtitem.hxx>
#include <editeng/lineitem.hxx>

namespace {
struct Style251 {
    const char16_t* name;
    const char16_t* parent;
    int fg, bg, height, bold, italic;
    bool underline, border;
};
// Generated cell styles

bool isBundled251(const OUString& url)
{
    osl::File input(url);
    if (input.open(osl_File_OpenFlag_Read) != osl::FileBase::E_None)
        throw css::uno::DeploymentException(u"Cannot open Calc styles: "_ustr + url);
    char buffer[1024];
    size_t pos = 0;
    for (;;) {
        sal_uInt64 count = 0;
        if (input.read(buffer, sizeof(buffer), count) != osl::FileBase::E_None)
            throw css::uno::DeploymentException(u"Cannot read Calc styles: "_ustr + url);
        if (!count)
            return pos == sizeof(bundled251)-1;
        if (count > sizeof(bundled251)-1-pos || std::memcmp(buffer, bundled251+pos, count))
            return false;
        pos += count;
    }
}

void applyStyle251(ScStyleSheetPool& pool, const Style251& style)
{
    auto& sheet = pool.Make(OUString(style.name), SfxStyleFamily::Para);
    sheet.SetParent(ScStyleNameConversion::ProgrammaticToDisplayName(
        OUString(style.parent), SfxStyleFamily::Para));
    auto& set = sheet.GetItemSet();
    if (style.bold >= 0)
        for (auto id : {ATTR_FONT_WEIGHT, ATTR_CJK_FONT_WEIGHT, ATTR_CTL_FONT_WEIGHT})
            set.Put(SvxWeightItem(style.bold ? WEIGHT_BOLD : WEIGHT_NORMAL, id));
    if (style.italic >= 0)
        for (auto id : {ATTR_FONT_POSTURE, ATTR_CJK_FONT_POSTURE, ATTR_CTL_FONT_POSTURE})
            set.Put(SvxPostureItem(style.italic ? ITALIC_NORMAL : ITALIC_NONE, id));
    if (style.height)
        for (auto id : {ATTR_FONT_HEIGHT, ATTR_CJK_FONT_HEIGHT, ATTR_CTL_FONT_HEIGHT})
            set.Put(SvxFontHeightItem(style.height, 100, id));
    if (style.fg >= 0)
        set.Put(SvxColorItem(Color(style.fg), ATTR_FONT_COLOR));
    if (style.underline) {
        SvxUnderlineItem item(LINESTYLE_SINGLE, ATTR_FONT_UNDERLINE);
        if (style.fg >= 0)
            item.SetColor(Color(style.fg));
        set.Put(item);
    }
    if (style.bg >= 0)
        set.Put(SvxBrushItem(Color(style.bg), ATTR_BACKGROUND));
    if (style.border) {
        SvxBoxItem box(ATTR_BORDER);
        Color gray(0x808080);
        editeng::SvxBorderLine line(&gray, 15, SvxBorderLineStyle::SOLID);
        for (auto side : {SvxBoxItemLine::LEFT, SvxBoxItemLine::RIGHT,
                          SvxBoxItemLine::TOP, SvxBoxItemLine::BOTTOM})
            box.SetLine(&line, side);
        set.Put(SvxLineItem(ATTR_BORDER_BLTR));
        set.Put(SvxLineItem(ATTR_BORDER_TLBR));
        set.Put(box);
    }
}
}

void loadCalcStyles251(ScDocument& doc)
{
    OUString url(u"$BRAND_BASE_DIR/" LIBO_SHARE_FOLDER "/calc/styles.xml"_ustr);
    rtl::Bootstrap::expandMacros(url);
    auto& pool = *doc.GetStyleSheetPool();
    if (isBundled251(url)) {
        for (const auto& style : styles251)
            applyStyle251(pool, style);
    } else {
        // Installation-specific style definitions use the full ODS reader.
        OUString path;
        osl::FileBase::getSystemPathFromFileURL(url, path);
        auto* reader = ScFormatFilter::Get().GetOrcusFilters();
        if (!reader)
            throw css::uno::DeploymentException(u"Calc style importer is unavailable"_ustr);
        reader->importODS_Styles(doc, path);
    }
    pool.setAllParaStandard();
}
