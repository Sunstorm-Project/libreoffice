from pathlib import Path
p=Path('libvcllo.native')
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
s=Path('/src/vcl/source/image/ImplImageTree.cxx').read_text()
s=once(s,'using namespace css;', 'using namespace css;\n#include "indexed-icons251.inc"')
marker='        if (isVclDemo())\n            rNameAccess'
s=once(s,marker,'''        if (rIconSet.maURL.endsWith("/images_colibre.zip") && !std::getenv("SST251_STANDARD_ZIP")) {
            rtl::Reference<IndexedIcons251> index=new IndexedIcons251(rIconSet.maURL);
            if(index->ready()) {
                rNameAccess=index.get();
                if(std::getenv("SST251_ICON_TRACE")) std::fputs("Colibre direct index active\\n",stderr);
                return true;
            }
        }
'''+marker)
marker='    // PNG is priority'
s=once(s,marker,'''    if(dynamic_cast<IndexedIcons251*>(getCurrentIconSet().maNameAccess.get())) {
        for(const auto& key : { OUString(sNameWithNoExtension+".png"), OUString(sNameWithNoExtension+".svg") }) {
            auto found=rLinkHash.find(key);
            if(found!=rLinkHash.end()) return found->second;
            auto target=lookup251('L',key);
            if(!target.empty()) return rLinkHash.emplace(key,OUString::fromUtf8(target)).first->second;
        }
        return rIconName;
    }
'''+marker)
# Keep at most two scale caches per style. Live widgets retain their
# Bitmap handles when the image tree releases its own reference.
s=once(s,'    IconCache& rIconCache = getIconCache(rParameters);',
'''    auto& scales = getCurrentIconSet().maScaledIconCaches;
    auto found = scales.find(rParameters.mnScalePercentage);
    if (found == scales.end())
        return false;
    IconCache& rIconCache = found->second;''')
marker='    rSet.maScaledIconCaches.emplace(rParameters.mnScalePercentage, IconCache());'
s=once(s,marker,'''    if (rSet.maScaledIconCaches.size() >= 2)
        rSet.maScaledIconCaches.extract(rSet.maScaledIconCaches.begin());
'''+marker)
s=once(s,'''        getIconCache(rParameters)[rParameters.msName] = std::make_pair(rParameters.mbLocalized, rParameters.mrBitmap);''',
'''        const auto pixels = rParameters.mrBitmap.GetSizePixel();
        if (pixels.Width() <= 32 && pixels.Height() <= 32)
        {
            auto& icons = getIconCache(rParameters);
            auto key = getRealImageName(rParameters.msName);
            if (icons.size() >= 96 && icons.find(key) == icons.end())
                icons.erase(icons.begin());
            icons[key] = std::make_pair(rParameters.mbLocalized, rParameters.mrBitmap);
        }''')
Path('ImplImageTree251.cxx').write_text(s)
p.write_text(once(p.read_text(),'/tmp/check/workdir/CxxObject/vcl/source/image/ImplImageTree.o',str(Path('ImplImageTree251.o').resolve())))
