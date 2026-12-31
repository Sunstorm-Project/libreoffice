from pathlib import Path
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--source-only',type=Path)
parser.add_argument('--archive508',action='store_true')
args=parser.parse_args()
source=args.source_only
if args.archive508 and not source:
    parser.error('508 only applies to source reproduction')
s=((source or Path('/src'))/'vcl/source/app/salinst.cxx').read_text()
key='std::unique_ptr<weld::Builder>\nSalInstance::CreateBuilder'
assert s.count(key)==1
s=s.replace(key,'#include "motif-builder251.hxx"\n#include "strict251.hxx"\n#include "motif-message251.hxx"\n#include "owned251.hxx"\n'+key)
key='    return std::make_unique<SalInstanceBuilder>(pParentWidget, rUIRoot, rUIFile);'
assert s.count(key)==1
s=s.replace(key,'''    if(!Application::IsHeadlessModeEnabled() && !comphelper::LibreOfficeKit::isActive())
    {
        if(auto* page=dynamic_cast<weld::OwnedContainer251*>(pParent);page && page->pageHost251())
            return weld::buildPage251(*page,rUIRoot,rUIFile);
''' + ('' if args.archive508 else '''        if(auto* host=dynamic_cast<weld::Peer251*>(pParent);host && host->containerModel251())
        {
            const auto& type=host->part251()->type;
            if(type==u"GtkGrid" || type==u"GtkBox" || type==u"GtkFrame")
                return weld::buildPage251(*host,rUIRoot,rUIFile);
        }
''') + '''        if(auto builder=weld::tryForm251(pParentWidget,rUIRoot,rUIFile)) return builder;
        weld::fail251(rUIFile,OUString(),"CreateBuilder");
    }
'''+key)
key='    return std::make_unique<SalInstanceBuilder>(pParent, rUIRoot, rUIFile);'
assert s.count(key)==1
s=s.replace(key,'''    if (!Application::IsHeadlessModeEnabled() && !comphelper::LibreOfficeKit::isActive())
    {
        if(auto builder=weld::tryForm251(pParent,rUIRoot,rUIFile,true)) return builder;
        weld::fail251(rUIFile,OUString(),"CreateInterimBuilder");
    }
'''+key)
key='    VclPtrInstance<MessageDialog> xMessageDialog(pParentWidget, rPrimaryMessage, eMessageType,'
assert s.count(key)==1
s=s.replace(key,'''    if (!Application::IsHeadlessModeEnabled() && !comphelper::LibreOfficeKit::isActive())
    {
        weld::Prompt251 state;
        if(state.standard(eMessageType,eButtonsType,rPrimaryMessage))
            return weld::directMessage251(pParentWidget,state,rPrimaryMessage);
        weld::fail251({},{},"CreateMessageDialog");
    }
'''+key)
key='    return std::make_unique<SalInstanceColorChooserDialog>(std::move(pColorPickerDialog));'
assert s.count(key)==1
if not args.archive508:
    s=s.replace(key,'''    if (!Application::IsHeadlessModeEnabled() && !comphelper::LibreOfficeKit::isActive())
    {
        auto* dialog=dynamic_cast<weld::OwnedDialog251*>(pColorPickerDialog->getDialog());
        if(!dialog) weld::fail251({},{},"CreateColorChooserDialog");
        return std::make_unique<weld::OwnedColorChooser251>(*dialog,std::move(pColorPickerDialog));
    }
'''+key)
import os
if not source and os.getenv("DIRECT_TEST251")=="1":
    key='    if(!Application::IsHeadlessModeEnabled() && !comphelper::LibreOfficeKit::isActive())' 
    assert s.count(key)==1
    s=s.replace(key,'#include "direct-test251.inc"\n'+key)
Path('motif-builder251.cxx').write_text(s)
if source:
    raise SystemExit(0)
old='/tmp/check/workdir/CxxObject/vcl/source/app/salinst.o'
objects=Path('text-read251.list').read_text()
legacy='/tmp/check/workdir/CxxObject/vcl/source/window/dialog.o'
assert objects.count(legacy)==1
objects=objects.replace(legacy,'/out/media251/strict-dialog251.o')
assert objects.count(old)==1
Path('motif-builder251.list').write_text(objects.replace(old,'/out/media251/motif-builder251.o'))
