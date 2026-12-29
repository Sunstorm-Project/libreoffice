# SPDX-License-Identifier: MPL-2.0
"""Bound print-dialog resources independently of document and output resolution."""
from hashlib import sha256


def check(text, digest):
    if sha256(text.encode()).hexdigest() != digest:
        raise ValueError('review print lifecycle against upstream')


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review print path',old))
    return text.replace(old,new)


def controller(text):
    check(text,'2633ea9ec64b0681a80f9088ee95f522fbe01c207732af7cd03f1658fc13fe2b')
    start = text.index('class ImplPageCache')
    end = text.index('\n};',start)+3
    text = text[:start]+'''class ImplPageCache
{
    struct Entry
    {
        sal_Int32 number;
        GDIMetaFile page;
        PrinterController::PageSize size;
    };
    std::unique_ptr<Entry> current;

public:
    void invalidate() { current.reset(); }

    void insert(sal_Int32 number, const GDIMetaFile& page, const PrinterController::PageSize& size)
    {
        invalidate();
        // GetSizeBytes estimates action payloads, not allocator overhead.
        // Avoid walking long display lists which cannot meet the estimate.
        if (number >= 0 && page.GetActionSize() <= 2048 && page.GetSizeBytes() <= 65536)
            current.reset(new Entry{number, page, size});
    }

    bool get(sal_Int32 number, GDIMetaFile& page, PrinterController::PageSize& size)
    {
        if (!current || current->number != number)
        {
            // Release the prior page before generating the next one.
            invalidate();
            return false;
        }
        page = current->page;
        size = current->size;
        return true;
    }
};''' + text[end:]
    text = once(text, '    xController->resetPaperToLastConfigured();',
                '    xController->invalidatePageCache();\n    xController->resetPaperToLastConfigured();')
    text = once(text, '    mpImplData->mpWindow = nullptr;',
                '    invalidatePageCache();\n    mpImplData->mpWindow = nullptr;')
    return once(text, '''    if ( IsDisplayPrinter() )
        return false;''', '''    if ( IsDisplayPrinter() )
    {
        if (i_xController->getJobState() == css::view::PrintableState_JOB_STARTED)
            i_xController->setJobState(css::view::PrintableState_JOB_SPOOLING_FAILED);
        return false;
    }''')


def dialog(text):
    check(text,'c560385c63b89848facdce57a7ef2efa5fded2558fe134f44481d2e47be6c1a5')
    start = text.index('        Bitmap aPreviewBitmap(maPreviewBitmap);')
    end = text.index('\n    }',start)
    text = text[:start]+'''        if (maPreviewBitmap.GetSizePixel() == maPreviewSize)
            rRenderContext.DrawBitmap(aOffset, maPreviewBitmap);
        else if (!maPreviewBitmap.IsEmpty())
            rRenderContext.DrawBitmap(aOffset, maPreviewSize, maPreviewBitmap);''' + text[end:]
    text = once(text, '    if ( !hasPreview() )\n    {',
                '    if ( !hasPreview() )\n    {\n        maPController->invalidatePageCache();')
    text = once(text, '    if( mnCurPage >= nPages )',
                '    if (nPages <= 0)\n        maPController->invalidatePageCache();\n\n    if( mnCurPage >= nPages )')
    start = text.index('void PrintDialog::PrintPreviewWindow::preparePreviewBitmap()')
    end = text.index('    pPrerenderVDev->EnableOutput();',start)
    text = text[:start]+'''// Limit the offscreen surface even for a large sheet at printer DPI.
// Avoid integer products of unchecked dimensions on 32-bit Solaris.
static Size previewExtent251(Size requested, double factor)
{
    constexpr tools::Long limit = 262144;
    const double w = requested.Width(), h = requested.Height();
    if (w <= 0 || h <= 0 || w * h < 64)
        return Size();
    const double scale = std::min(factor, sqrt(double(limit) / (w * h)));
    const auto width = std::clamp<tools::Long>(tools::Long(w * scale), 1, limit);
    const auto height = std::clamp<tools::Long>(tools::Long(h * scale), 1, limit / width);
    return Size(width, height);
}

void PrintDialog::PrintPreviewWindow::preparePreviewBitmap()
{
    const Size target = previewExtent251(maPreviewSize, 1.0);
    if (target.IsEmpty() || !maReplacementString.isEmpty())
    {
        maPreviewBitmap = Bitmap();
        return;
    }
    if (target == maPreviewBitmap.GetSizePixel())
        return;
    maPreviewBitmap = Bitmap();
    ScopedVclPtrInstance<VirtualDevice> pPrerenderVDev(*Application::GetDefaultDevice());
    pPrerenderVDev->SetReferenceDevice(mnDPIX, mnDPIY);
    const MapMode mm(MapUnit::Map100thMM);
    const auto logicalWidth = pPrerenderVDev->PixelToLogic(target, mm).Width();
    if (logicalWidth < 1)
        return;
    // tdf#141761: keep the extra form-control precision where it fits.
    const double factor = std::max(1.0, 0.2 * maOrigSize.Width() / logicalWidth);
    const Size surface = previewExtent251(target, factor);
    if (!pPrerenderVDev->SetOutputSizePixel(surface, false))
        return;
    const Size aLogicSize = pPrerenderVDev->PixelToLogic(surface, mm);
    const double fScale = maOrigSize.Width() > 0
        ? double(aLogicSize.Width()) / maOrigSize.Width() : 1.0;

''' + text[end:]
    start = text.index('    // Copy, Scale and Paint Metafile')
    end = text.index('\n}',start)
    return text[:start]+'''    {
        GDIMetaFile page(maMtf);
        page.WindStart();
        page.Scale(fScale, fScale);
        page.WindStart();
        page.Play(*pPrerenderVDev, Point(0, 0), aLogicSize);
    }
    pPrerenderVDev->SetMapMode(MapMode(MapUnit::MapPixel));
    maPreviewBitmap = pPrerenderVDev->GetBitmap(Point(0, 0), surface);
    pPrerenderVDev.disposeAndClear();
    if (surface != target)
        maPreviewBitmap.Scale(target, BmpScaleFlag::BestQuality);''' + text[end:]


def spool(text):
    check(text,'e974f1c18022677d1f58fdf942d6657fbffc2a9e711a84b65a2f840453fb2535')
    text = once(text, '''    if( Application::GetSettings().GetMiscSettings().GetDisablePrinting() )
        return;

    if (!isPrinterInit())
    {
        // #i45389# start background printer detection
        psp::PrinterInfoManager::get();
        return;
    }''', '''    // A focus event is not a request to discover printers.
    if (!isPrinterInit() || Application::GetSettings().GetMiscSettings().GetDisablePrinting())
        return;''')
    text = once(text, '    bool bSuccess(true);\n    // spool files', '    // spool files')
    text = once(text, '    bool bAborted = false;', '    bool bAborted = false;\n    bool bSuccess = true;')
    text = once(text, '                    xWriter->Emit();',
                '                    bSuccess &= xWriter->Emit();\n                    xWriter.reset();')
    text = once(text, '''    if( xWriter )
        xWriter->Emit();''', '''    if (xWriter)
    {
        if (!bAborted)
            bSuccess &= xWriter->Emit();
        xWriter.reset();
    }''')
    text = once(text, 'if (!bAborted && bFax)', 'if (bSuccess && !bAborted && bFax)')
    text = once(text, 'if( ! i_pFileName && ! bAborted )',
                'if( bSuccess && !i_pFileName && !bAborted )')
    text = once(text, '                for( size_t i = 0; i < aPDFFiles.size(); i++ )',
                '                for( size_t i = 0; bSuccess && i < aPDFFiles.size(); i++ )')
    text = once(text, '        while (!aFaxNumbers.empty());', '        while (bSuccess && !aFaxNumbers.empty());')
    text = once(text, '            for( int nCurJob = 0; nCurJob < nOuterJobs; nCurJob++ )',
                '            for( int nCurJob = 0; bSuccess && nCurJob < nOuterJobs; nCurJob++ )')
    text = once(text, '                        std::vector< char > buffer( 0x10000, 0 );\n', '')
    marker = 'bool PspSalPrinter::StartJob( const OUString* i_pFileName'
    text = once(text, marker, '''static __attribute__((noinline)) bool copyPrint251(oslFileHandle file, FILE* spool)
{
    char buffer[8192];
    for (;;)
    {
        sal_uInt64 count = 0;
        if (osl_readFile(file, buffer, sizeof buffer, &count) != osl_File_E_None)
            return false;
        if (!count)
            return fflush(spool) == 0;
        if (fwrite(buffer, 1, count, spool) != count)
            return false;
    }
}

''' + marker)
    start = text.index('                            sal_uInt64 nBytesRead = 0;')
    end = text.index('                            OUStringBuffer aBuf',start)
    text = text[:start]+'''                            // endSpool owns the stream even if copying fails.
                            bSuccess = copyPrint251(pFile, fp);
''' + text[end:]
    text = once(text, '                    osl_createTempFile( nullptr, nullptr, &aPDFUrl.pData );',
                '                    bSuccess &= osl_createTempFile(nullptr, nullptr, &aPDFUrl.pData) == osl_File_E_None;')
    text = once(text, '                    osl_getFileURLFromSystemPath( aPDFUrl.pData, &aTmp.pData );',
                '                    bSuccess &= osl_getFileURLFromSystemPath(aPDFUrl.pData, &aTmp.pData) == osl_File_E_None;')
    text = once(text, '                // save current file and paper format', '''                if (!bSuccess)
                {
                    if (!i_pFileName && !aPDFUrl.isEmpty())
                        osl_removeFile(aPDFUrl.pData);
                    if (nPage != nAllPages-1)
                    {
                        i_rController.setLastPage(true);
                        i_rController.getFilteredPageFile(nPage, aPageFile);
                    }
                    break;
                }
                // save current file and paper format''')
    return once(text, '''                            bFirstJob = false;
                        }
                    }
                    osl_closeFile( pFile );''', '''                            bFirstJob = false;
                        }
                        else
                            bSuccess = false;
                    }
                    else
                        bSuccess = false;
                    if (pFile)
                        osl_closeFile(pFile);''')


units = {'vcl/source/gdi/print3.cxx':controller,
         'vcl/source/window/printdlg.cxx':dialog,
         'vcl/unx/generic/print/genprnpsp.cxx':spool}
