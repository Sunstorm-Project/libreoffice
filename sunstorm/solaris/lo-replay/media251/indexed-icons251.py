from pathlib import Path
import argparse
cli=argparse.ArgumentParser()
cli.add_argument('--source-only',type=Path,metavar='SOURCE_ROOT')
cli.add_argument('--control',action='store_true',help='reconstruct the archived 508 source for comparison')
args=cli.parse_args()
root=args.source_only
if args.control and root is None:
    cli.error('control is only available for source comparisons')
p=Path('libvcllo.native')
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
s=((root or Path('/src'))/'vcl/source/image/ImplImageTree.cxx').read_text()
if args.control:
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
else:
    marker='ImplImageTree::ImplImageTree()'
    s=once(s,marker,'#include "indexed-icons251.inc"\n\n'+marker)
    marker='        if (isVclDemo())\n            rNameAccess'
    s=once(s,marker,'''        if (rIconSet.maURL.endsWith("/images_colibre.zip")) {
            rtl::Reference<IndexedIcons251> index=new IndexedIcons251(rIconSet.maURL);
            if(!index->ready())
                throw uno::RuntimeException(u"Cannot open indexed Colibre archive "_ustr + rIconSet.maURL);
            rNameAccess=index.get();
            if(std::getenv("SST251_ICON_TRACE")) std::fputs("Colibre direct index active\\n",stderr);
            return true;
        }
'''+marker)
    marker='    OUString sNameWithNoExtension = getNameNoExtension(rIconName);'
    s=once(s,marker,'''    if(dynamic_cast<IndexedIcons251*>(getCurrentIconSet().maNameAccess.get()))
        return indexedLink251(rLinkHash,rIconName);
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
# Native indexed icons already have a seekable, validated payload. Decode
# synchronously while the Sequence owns it, avoiding a second image copy.
s=once(s,'void loadImageFromStream(std::shared_ptr<SvStream> const & xStream,',
       'void loadImageFromStream(SvStream& rStream,')
start=s.index('void loadImageFromStream(SvStream& rStream,')
stop=s.index('} // end anonymous namespace',start)
s=s[:start]+s[start:stop].replace('*xStream','rStream')+s[stop:]
s=once(s,'loadImageFromStream(wrapStream(aStream),', 'loadImageFromStream(*wrapStream(aStream),')
marker='    for (OUString const & rPath : rPaths)\n    {\n        if (rNameAccess->hasByName(rPath))'
s=once(s,marker,'''    if (auto* index = dynamic_cast<IndexedIcons251*>(rNameAccess.get()))
    {
        for (auto const& path : rPaths)
        {
            auto entry = lookup251('I', path);
            if (entry.empty())
                continue;
            auto bytes = index->readEntry(entry);
            SvMemoryStream stream(bytes.getArray(), bytes.getLength(), StreamMode::READ);
            loadImageFromStream(stream, path, rParameters);
            return true;
        }
        return false;
    }

'''+marker)
# Only scaled, dark or vector images can create persistent variants.
s=once(s,'''    OUString aVariant = createVariant(rParameters);
    if (loadDiskCachedVersion(aVariant, rParameters))
        return true;''','''    OUString aVariant;
    if (!indexedPngOnly251 || !dynamic_cast<IndexedIcons251*>(getCurrentIconSet().maNameAccess.get())
        || rParameters.convertToDarkTheme() || rParameters.scalePercentage() > 100)
    {
        aVariant = createVariant(rParameters);
        if (loadDiskCachedVersion(aVariant, rParameters))
            return true;
    }''')
Path('ImplImageTree251.cxx').write_text(s)
if root is None:
    p.write_text(once(p.read_text(),'/tmp/check/workdir/CxxObject/vcl/source/image/ImplImageTree.o',str(Path('ImplImageTree251.o').resolve())))
