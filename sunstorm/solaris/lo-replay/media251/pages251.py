from pathlib import Path
base=Path('/src/sd/source/ui/slidesorter/view')
s=(base/'SlsTheme.cxx').read_text()
s=s[:s.index('const Color Black')]+s[s.index('Theme::Theme ('):]
s=s[:s.index('    maColor[Color_PageNumberDefault]')]+s[s.index('    Update(rpProperties);'):]
s=s[:s.index('    // Set up colors.')]+'''    (void)rpProperties;
    const auto& style = Application::GetSettings().GetStyleSettings();
    const Color face = style.GetFaceColor();
    const Color ink = style.GetWindowTextColor();
    maBackgroundColor = face;
    maColor[Color_Background] = face;
    maColor[Color_Selection] = ink;
    maColor[Color_PageCountFontColor] = face;
    maColor[Color_PreviewBorder] = style.GetShadowColor();
    maColor[Color_PageNumberDefault] = ink;
    maColor[Color_PageNumberHover] = face;
    maColor[Color_PageNumberHighContrast] = ink;
    maColor[Color_PageNumberBrightBackground] = ink;
    maColor[Color_PageNumberDarkBackground] = ink;
    maGradients.resize(GradientColorType_Size_);
    for (int i=0; i<GradientColorType_Size_; ++i) {
        const auto state=static_cast<GradientColorType>(i);
        auto& g=GetGradient(state);
        bool selected=state==Gradient_SelectedPage || state==Gradient_MouseOverSelected ||
            state==Gradient_SelectedAndFocusedPage || state==Gradient_MouseOverSelectedAndFocusedPage;
        g.maFillColor1=g.maFillColor2=selected ? ink : face;
        g.maBorderColor1=state==Gradient_NormalPage ? face : style.GetLightColor();
        g.maBorderColor2=state==Gradient_NormalPage ? face : style.GetShadowColor();
    }

'''+s[s.index('    // Set up icons.'):]
s=s[:s.index('void Theme::SetGradient (')]+s[s.index('const Bitmap& Theme::GetIcon'):]
s=s.replace('        InitializeIcon(Icon_RawShadow, IMAGE_SHADOW);','').replace('        InitializeIcon(Icon_FocusBorder, IMAGE_FOCUS_BORDER);','')
Path('SlsTheme251.cxx').write_text(s)
s=(base/'SlsPageObjectPainter.cxx').read_text()
s=s[:s.index(',\n      mpShadowPainter(')]+'''\n{
}

'''+s[s.index('PageObjectPainter::~'):]
i=s.index('Color PageObjectPainter::GetPageTextColor')
s=s[:s.index('{',i)]+'''{
    return mpTheme->GetColor(rpDescriptor->HasState(model::PageDescriptor::ST_Selected)
        ? Theme::Color_PageNumberHover : Theme::Color_PageNumberDefault);
'''+s[s.index('\n}',i):]
s=s[:s.index('    // Paint the slide area with a linear gradient')]+'''    rDevice.SetFillColor(mpTheme->GetGradientColor(eColorType, Theme::GradientColorClass::Fill1));
    rDevice.DrawRect(aPageObjectBox);
    PaintBorder(rDevice, eColorType, aPageObjectBox);
    if (bHasFocusBorder) {
        rDevice.SetFillColor();
        rDevice.SetLineColor(Application::GetSettings().GetStyleSettings().GetAccentColor());
        rDevice.DrawRect(aFocusSize);
    }
'''+s[s.index('\n}',s.index('    mpShadowPainter->PaintFrame')):]
Path('SlsPageObjectPainter251.cxx').write_text('#include <vcl/svapp.hxx>\n#include <vcl/settings.hxx>\n'+s)
s=Path('/tmp/check/workdir/LinkTarget/Library/libsdlo.so.objectlist').read_text()
for name in ['SlsTheme','SlsPageObjectPainter']:
    old='/tmp/check/workdir/CxxObject/sd/source/ui/slidesorter/view/'+name+'.o'
    assert s.count(old)==1
    s=s.replace(old,'/out/media251/'+name+'251.o')
Path('pages251.list').write_text(s)

# Range::Len() includes both ends. Leave headroom for adding a page
# increment before clamping the thumb on 32-bit Solaris.
src = Path('/src/sd/source/ui/view/viewshe2.cxx').read_text()
old = '::tools::Long nRangeMax = std::numeric_limits<int>::max();'
assert src.count(old) == 1
Path('viewshe2251.cxx').write_text(src.replace(old,old[:-1]+' / 2;'))
old = '/tmp/check/workdir/CxxObject/sd/source/ui/view/viewshe2.o'
assert s.count(old) == 1
Path('pages251.list').write_text(s.replace(old,'/out/media251/viewshe2251.o'))
