// SPDX-License-Identifier: MPL-2.0
// These stock toolbar slots require values. Keep the icon and section
// geometry, and request the choices only for the duration of activation.
#include "form251.h"
#include <algorithm>
#include <comphelper/processfactory.hxx>
#include <com/sun/star/awt/XDevice.hpp>
#include <com/sun/star/awt/XToolkit.hpp>
#include <com/sun/star/awt/XWindow.hpp>
#include <com/sun/star/awt/XWindowPeer.hpp>
#include <com/sun/star/beans/XPropertySet.hpp>
#include <com/sun/star/container/XNameAccess.hpp>
#include <com/sun/star/frame/XFrame.hpp>
#include <com/sun/star/frame/XController.hpp>
#include <com/sun/star/frame/XModel.hpp>
#include <com/sun/star/style/XStyleFamiliesSupplier.hpp>
#include <svl/style.hxx>
#include <tools/fontenum.hxx>
#include <com/sun/star/table/BorderLine2.hpp>
#include <com/sun/star/table/BorderLineStyle.hpp>
#include <com/sun/star/drawing/LineStyle.hpp>
#include <com/sun/star/drawing/FillStyle.hpp>
#include <com/sun/star/drawing/PolyPolygonBezierCoords.hpp>

// Private UNO sequence metadata, never a plugin API.
asm(".hidden _ZN3com3sun4star3uno8SequenceINS1_3awt14FontDescriptorEE7s_pTypeE");

extern "C" int sst251_form_v33(unsigned long,const char*,item251*,int,int,int,int,
                               change251,void*,layout251*);

namespace {
// Begin generated palette records (palette251.py)
static const char* palette251(const Tool251* tools,const OUString& url) {
    if(tools==swriterTools) {
        if(url==u".uno:InsertFieldCtrl") return // modules/swriter/popupmenu/insertfield.xml
            ".uno:InsertPageNumberField\000Page Number Field\000"
            ".uno:InsertPageCountField\000Page Count\000"
            ".uno:InsertPageCountInRangeField\000Page Count In Range\000"
            ".uno:InsertDateField\000Date (fixed)\000"
            ".uno:InsertDateFieldVar\000Date (variable)\000"
            ".uno:InsertTimeField\000Time (fixed)\000"
            ".uno:InsertTimeFieldVar\000Time (variable)\000"
            ".uno:InsertTitleField\000Title\000"
            ".uno:InsertAuthorField\000First Author\000"
            ".uno:InsertTopicField\000Subject\000"
            "|.uno:InsertField\000More Fields...\000";
        if(url==u".uno:BasicShapes") return // modules/swriter/toolbar/basicshapes.xml
            ".uno:BasicShapes.rectangle\000Rectangle\000"
            ".uno:BasicShapes.round-rectangle\000Rectangle, Rounded\000"
            ".uno:BasicShapes.quadrat\000Square\000"
            ".uno:BasicShapes.round-quadrat\000Square, Rounded\000"
            ".uno:BasicShapes.parallelogram\000Parallelogram\000"
            ".uno:BasicShapes.trapezoid\000Trapezoid\000"
            "|.uno:BasicShapes.ellipse\000Ellipse\000"
            ".uno:BasicShapes.circle\000Circle\000"
            ".uno:BasicShapes.circle-pie\000Circle Pie\000"
            ".uno:CircleCut\000Circle Segment\000"
            ".uno:Arc\000Arc\000"
            ".uno:BasicShapes.block-arc\000Block Arc\000"
            "|.uno:BasicShapes.isosceles-triangle\000Isosceles Triangle\000"
            ".uno:BasicShapes.right-triangle\000Right Triangle\000"
            ".uno:BasicShapes.diamond\000Diamond\000"
            ".uno:BasicShapes.pentagon\000Pentagon\000"
            ".uno:BasicShapes.hexagon\000Hexagon\000"
            ".uno:BasicShapes.octagon\000Octagon\000"
            "|.uno:BasicShapes.can\000Cylinder\000"
            ".uno:BasicShapes.cube\000Cuboid\000"
            ".uno:BasicShapes.paper\000Folded Corner\000"
            ".uno:BasicShapes.cross\000Cross\000"
            ".uno:BasicShapes.frame\000Frame\000"
            ".uno:BasicShapes.ring\000Ring\000"
            "|.uno:BasicShapes.sinusoid\000Sinusoid\000";
        if(url==u".uno:AnchorMenu") return // modules/swriter/popupmenu/anchor.xml
            ".uno:SetAnchorToPara\000Anchor To Paragraph\000"
            ".uno:SetAnchorAtChar\000Anchor to Character\000"
            ".uno:SetAnchorToChar\000Anchor as Character\000"
            ".uno:SetAnchorToFrame\000Anchor To Frame\000";
        if(url==u".uno:InsertCtrl") return // modules/swriter/toolbar/insertbar.xml
            ".uno:InsertTable\000Table\000"
            ".uno:InsertSection\000Columns\000"
            ".uno:InsertFrameInteract\000Insert Frame Interactively\000"
            "|.uno:InsertFootnote\000Footnote\000"
            ".uno:InsertEndnote\000Endnote\000"
            ".uno:InsertAnnotation\000Comment\000"
            ".uno:InsertBookmark\000Bookmark...\000"
            "|.uno:EditGlossary\000AutoText...\000"
            ".uno:InsertSymbol\000Symbol\000"
            ".uno:InsertFieldCtrl\000Field\000"
            "|.uno:InsertGraphic\000Image...\000"
            ".uno:InsertAVMedia\000Media\000"
            ".uno:InsertObjectStarMath\000Formula Object...\000"
            ".uno:InsertObjectChart\000Chart...\000"
            "|.uno:InsertMultiIndex\000Table of Contents\000"
            ".uno:InsertIndexesEntry\000Insert Index Entry\000";
        if(url==u".uno:OptimizeTable") return // modules/swriter/toolbar/optimizetablebar.xml
            ".uno:SetMinimalRowHeight\000Minimal Row Height\000"
            ".uno:SetMinimalColumnWidth\000Minimal Column Width\000"
            ".uno:SetOptimalRowHeight\000Optimal Row Height\000"
            ".uno:SetOptimalColumnWidth\000Optimal Column Width\000"
            ".uno:DistributeRows\000Distribute Rows Evenly\000"
            ".uno:DistributeColumns\000Distribute Columns Evenly\000";
        if(url==u".uno:RecordTrackedChangesMenu") return // modules/swriter/popupmenu/recordtrackedchanges.xml
            ".uno:TrackChangesInAllViews\000Record changes in all views\000"
            ".uno:TrackChangesInThisView\000Record changes in this view\000";
        if(url==u".uno:ShowTrackedChangesMenu") return // modules/swriter/popupmenu/showtrackedchanges.xml
            ".uno:SetTrackedChangesInText\000Show All Changes Inline\000"
            ".uno:SetTrackedDeletionsInMargin\000Show Deletions In Margin\000"
            ".uno:SetTrackedInsertionsInMargin\000Show Insertions In Margin\000";
        if(url==u".uno:SymbolShapes") return // modules/swriter/toolbar/symbolshapes.xml
            ".uno:SymbolShapes.smiley\000Smiley Face\000"
            ".uno:SymbolShapes.heart\000Heart\000"
            ".uno:SymbolShapes.sun\000Sun\000"
            ".uno:SymbolShapes.moon\000Moon\000"
            ".uno:SymbolShapes.cloud\000Cloud\000"
            ".uno:SymbolShapes.lightning\000Lightning Bolt\000"
            "|.uno:SymbolShapes.flower\000Flower\000"
            ".uno:SymbolShapes.forbidden\000Prohibited\000"
            ".uno:SymbolShapes.puzzle\000Puzzle\000"
            ".uno:SymbolShapes.quad-bevel\000Square Bevel\000"
            ".uno:SymbolShapes.octagon-bevel\000Octagon Bevel\000"
            ".uno:SymbolShapes.diamond-bevel\000Diamond Bevel\000"
            "|.uno:SymbolShapes.bracket-pair\000Double Bracket\000"
            ".uno:SymbolShapes.left-bracket\000Left Bracket\000"
            ".uno:SymbolShapes.right-bracket\000Right Bracket\000"
            ".uno:SymbolShapes.brace-pair\000Double Brace\000"
            ".uno:SymbolShapes.left-brace\000Left Brace\000"
            ".uno:SymbolShapes.right-brace\000Right Brace\000";
        if(url==u".uno:ArrowShapes") return // modules/swriter/toolbar/arrowshapes.xml
            ".uno:ArrowShapes.right-arrow\000Right Arrow\000"
            ".uno:ArrowShapes.left-arrow\000Left Arrow\000"
            ".uno:ArrowShapes.down-arrow\000Down Arrow\000"
            ".uno:ArrowShapes.up-arrow\000Up Arrow\000"
            ".uno:ArrowShapes.left-right-arrow\000Left and Right Arrow\000"
            ".uno:ArrowShapes.up-down-arrow\000Up and Down Arrow\000"
            "|.uno:ArrowShapes.circular-arrow\000Circular Arrow\000"
            ".uno:ArrowShapes.s-sharped-arrow\000S-shaped Arrow\000"
            ".uno:ArrowShapes.split-arrow\000Split Arrow\000"
            ".uno:ArrowShapes.split-round-arrow\000Right or Left Arrow\000"
            ".uno:ArrowShapes.quad-arrow\0004-way Arrow\000"
            ".uno:ArrowShapes.corner-right-arrow\000Corner Right Arrow\000"
            "|.uno:ArrowShapes.chevron\000Chevron\000"
            ".uno:ArrowShapes.pentagon-right\000Pentagon\000"
            ".uno:ArrowShapes.striped-right-arrow\000Striped Right Arrow\000"
            ".uno:ArrowShapes.up-right-down-arrow\000Up, Right and Down Arrow\000"
            ".uno:ArrowShapes.notched-right-arrow\000Notched Right Arrow\000"
            ".uno:ArrowShapes.up-right-arrow\000Up and Right Arrow\000"
            "|.uno:ArrowShapes.right-arrow-callout\000Right Arrow Callout\000"
            ".uno:ArrowShapes.left-arrow-callout\000Left Arrow Callout\000"
            ".uno:ArrowShapes.down-arrow-callout\000Down Arrow Callout\000"
            ".uno:ArrowShapes.up-arrow-callout\000Up Arrow Callout\000"
            ".uno:ArrowShapes.left-right-arrow-callout\000Left and Right Arrow Callout\000"
            ".uno:ArrowShapes.up-down-arrow-callout\000Up and Down Arrow Callout\000"
            "|.uno:ArrowShapes.quad-arrow-callout\0004-way Arrow Callout\000"
            ".uno:ArrowShapes.up-right-arrow-callout\000Up and Right Arrow Callout\000";
        if(url==u".uno:FlowChartShapes") return // modules/swriter/toolbar/flowchartshapes.xml
            ".uno:FlowChartShapes.flowchart-process\000Flowchart: Process\000"
            ".uno:FlowChartShapes.flowchart-alternate-process\000Flowchart: Alternate Process\000"
            ".uno:FlowChartShapes.flowchart-decision\000Flowchart: Decision\000"
            ".uno:FlowChartShapes.flowchart-data\000Flowchart: Data\000"
            ".uno:FlowChartShapes.flowchart-predefined-process\000Flowchart: Predefined Process\000"
            ".uno:FlowChartShapes.flowchart-internal-storage\000Flowchart: Internal Storage\000"
            "|.uno:FlowChartShapes.flowchart-document\000Flowchart: Document\000"
            ".uno:FlowChartShapes.flowchart-multidocument\000Flowchart: Multidocument\000"
            ".uno:FlowChartShapes.flowchart-terminator\000Flowchart: Terminator\000"
            ".uno:FlowChartShapes.flowchart-preparation\000Flowchart: Preparation\000"
            ".uno:FlowChartShapes.flowchart-manual-input\000Flowchart: Manual Input\000"
            ".uno:FlowChartShapes.flowchart-manual-operation\000Flowchart: Manual Operation\000"
            "|.uno:FlowChartShapes.flowchart-connector\000Flowchart: Connector\000"
            ".uno:FlowChartShapes.flowchart-off-page-connector\000Flowchart: Off-page Connector\000"
            ".uno:FlowChartShapes.flowchart-card\000Flowchart: Card\000"
            ".uno:FlowChartShapes.flowchart-punched-tape\000Flowchart: Punched Tape\000"
            ".uno:FlowChartShapes.flowchart-summing-junction\000Flowchart: Summing Junction\000"
            ".uno:FlowChartShapes.flowchart-or\000Flowchart: Or\000"
            "|.uno:FlowChartShapes.flowchart-collate\000Flowchart: Collate\000"
            ".uno:FlowChartShapes.flowchart-sort\000Flowchart: Sort\000"
            ".uno:FlowChartShapes.flowchart-extract\000Flowchart: Extract\000"
            ".uno:FlowChartShapes.flowchart-merge\000Flowchart: Merge\000"
            ".uno:FlowChartShapes.flowchart-stored-data\000Flowchart: Stored Data\000"
            ".uno:FlowChartShapes.flowchart-delay\000Flowchart: Delay\000"
            "|.uno:FlowChartShapes.flowchart-sequential-access\000Flowchart: Sequential Access\000"
            ".uno:FlowChartShapes.flowchart-magnetic-disk\000Flowchart: Magnetic Disc\000"
            ".uno:FlowChartShapes.flowchart-direct-access-storage\000Flowchart: Direct Access Storage\000"
            ".uno:FlowChartShapes.flowchart-display\000Flowchart: Display\000";
        if(url==u".uno:CalloutShapes") return // modules/swriter/toolbar/calloutshapes.xml
            ".uno:CalloutShapes.rectangular-callout\000Rectangular Callout\000"
            ".uno:CalloutShapes.round-rectangular-callout\000Rounded Rectangular Callout\000"
            ".uno:CalloutShapes.round-callout\000Round Callout\000"
            ".uno:CalloutShapes.cloud-callout\000Cloud\000"
            "|.uno:CalloutShapes.line-callout-1\000Line Callout 1\000"
            ".uno:CalloutShapes.line-callout-2\000Line Callout 2\000"
            ".uno:CalloutShapes.line-callout-3\000Line Callout 3\000";
        if(url==u".uno:StarShapes") return // modules/swriter/toolbar/starshapes.xml
            ".uno:StarShapes.star4\0004-Point Star\000"
            ".uno:StarShapes.star5\0005-Point Star\000"
            ".uno:StarShapes.star6\0006-Point Star\000"
            ".uno:StarShapes.star8\0008-Point Star\000"
            ".uno:StarShapes.star12\00012-Point Star\000"
            ".uno:StarShapes.star24\00024-Point Star\000"
            "|.uno:StarShapes.bang\000Explosion\000"
            ".uno:StarShapes.vertical-scroll\000Vertical Scroll\000"
            ".uno:StarShapes.horizontal-scroll\000Horizontal Scroll\000"
            ".uno:StarShapes.signet\000Signet\000"
            ".uno:StarShapes.doorplate\000Doorplate\000"
            ".uno:StarShapes.concave-star6\0006-Point Star, Concave\000";
        if(url==u".uno:ArrowsToolbox") return // modules/swriter/toolbar/arrowsbar.xml
            ".uno:LineArrowEnd\000Line Ends with Arrow\000"
            ".uno:LineCircleArrow\000Line with Circle/Arrow\000"
            ".uno:LineSquareArrow\000Line with Square/Arrow\000"
            ".uno:LineArrows\000Line with Arrows\000"
            "|.uno:LineArrowStart\000Line Starts with Arrow\000"
            ".uno:LineArrowCircle\000Line with Arrow/Circle\000"
            ".uno:LineArrowSquare\000Line with Arrow/Square\000"
            ".uno:Line\000Line\000"
            "|.uno:MeasureLine\000Dimension Line\000"
            ".uno:Line_Diagonal\000Line (45 degrees)\000";
        if(url==u".uno:LineToolbox") return // modules/swriter/toolbar/linesbar.xml
            ".uno:BezierFill\000Curve, Filled\000"
            ".uno:Polygon\000Polygon, Filled\000"
            ".uno:Polygon_Diagonal\000Polygon (45 degrees), Filled\000"
            ".uno:Freeline\000Freeform Line, Filled\000"
            "|.uno:Bezier_Unfilled\000Curve\000"
            ".uno:Polygon_Unfilled\000Polygon\000"
            ".uno:Polygon_Diagonal_Unfilled\000Polygon (45 degrees)\000"
            ".uno:Freeline_Unfilled\000Freeform Line\000";
        if(url==u".uno:ConnectorToolbox") return // modules/swriter/toolbar/connectorsbar.xml
            ".uno:ConnectorArrowEnd\000Connector Ends with Arrow\000"
            ".uno:ConnectorLineArrowEnd\000Straight Connector ends with Arrow\000"
            ".uno:ConnectorCurveArrowEnd\000Curved Connector Ends with Arrow\000"
            ".uno:ConnectorLinesArrowEnd\000Line Connector Ends with Arrow\000"
            "|.uno:Connector\000Connector\000"
            ".uno:ConnectorLine\000Straight Connector\000"
            ".uno:ConnectorCurve\000Curved Connector\000"
            ".uno:ConnectorLines\000Line Connector\000"
            "|.uno:ConnectorArrows\000Connector with Arrows\000"
            ".uno:ConnectorLineArrows\000Straight Connector with Arrows\000"
            ".uno:ConnectorCurveArrows\000Curved Connector with Arrows\000"
            ".uno:ConnectorLinesArrows\000Line Connector with Arrows\000";
        if(url==u".uno:ObjectAlign") return // modules/swriter/toolbar/alignmentbar.xml
            ".uno:ObjectAlignLeft\000Left\000"
            ".uno:AlignCenter\000Centered\000"
            ".uno:ObjectAlignRight\000Right\000"
            "|.uno:AlignUp\000Top\000"
            ".uno:AlignMiddle\000Middle\000"
            ".uno:AlignDown\000Bottom\000";
        if(url==u".uno:FontworkShapeType") return // modules/swriter/toolbar/fontworkshapetype.xml
            ".uno:FontworkShapeType.fontwork-plain-text\000Plain Text\000"
            ".uno:FontworkShapeType.fontwork-wave\000Wave\000"
            ".uno:FontworkShapeType.fontwork-inflate\000Inflate\000"
            ".uno:FontworkShapeType.fontwork-stop\000Stop\000"
            ".uno:FontworkShapeType.fontwork-curve-up\000Curve Up\000"
            ".uno:FontworkShapeType.fontwork-curve-down\000Curve Down\000"
            "|.uno:FontworkShapeType.fontwork-triangle-up\000Triangle Up\000"
            ".uno:FontworkShapeType.fontwork-triangle-down\000Triangle Down\000"
            ".uno:FontworkShapeType.fontwork-fade-right\000Fade Right\000"
            ".uno:FontworkShapeType.fontwork-fade-left\000Fade Left\000"
            ".uno:FontworkShapeType.fontwork-fade-up\000Fade Up\000"
            ".uno:FontworkShapeType.fontwork-fade-down\000Fade Down\000"
            "|.uno:FontworkShapeType.fontwork-slant-up\000Slant Up\000"
            ".uno:FontworkShapeType.fontwork-slant-down\000Slant Down\000"
            ".uno:FontworkShapeType.fontwork-fade-up-and-right\000Fade Up and Right\000"
            ".uno:FontworkShapeType.fontwork-fade-up-and-left\000Fade Up and Left\000"
            ".uno:FontworkShapeType.fontwork-chevron-up\000Chevron Up\000"
            ".uno:FontworkShapeType.fontwork-chevron-down\000Chevron Down\000"
            "|.uno:FontworkShapeType.fontwork-arch-up-curve\000Arch Up (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-down-curve\000Arch Down (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-left-curve\000Arch Left (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-right-curve\000Arch Right (Curve)\000"
            ".uno:FontworkShapeType.fontwork-circle-curve\000Circle (Curve)\000"
            ".uno:FontworkShapeType.fontwork-open-circle-curve\000Open Circle (Curve)\000"
            "|.uno:FontworkShapeType.fontwork-arch-up-pour\000Arch Up (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-down-pour\000Arch Down (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-left-pour\000Arch Left (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-right-pour\000Arch Right (Pour)\000"
            ".uno:FontworkShapeType.fontwork-circle-pour\000Circle (Pour)\000"
            ".uno:FontworkShapeType.fontwork-open-circle-pour\000Open Circle (Pour)\000";
        if(url==u".uno:GraphicFilterToolbox") return // modules/swriter/toolbar/graffilterbar.xml
            ".uno:GraphicFilterInvert\000Invert\000"
            ".uno:GraphicFilterSmooth\000Smooth\000"
            ".uno:GraphicFilterSharpen\000Sharpen\000"
            ".uno:GraphicFilterRemoveNoise\000Remove Noise\000"
            "|.uno:GraphicFilterSolarize\000Solarization\000"
            ".uno:GraphicFilterSepia\000Aging\000"
            ".uno:GraphicFilterPoster\000Posterize\000"
            ".uno:GraphicFilterPopart\000Pop Art\000"
            "|.uno:GraphicFilterSobel\000Charcoal Sketch\000"
            ".uno:GraphicFilterRelief\000Relief\000"
            ".uno:GraphicFilterMosaic\000Mosaic\000";
        if(url==u".uno:LineSpacing") return // native/swriter/LineSpacing
            ".uno:SpacePara1\000Single\000"
            ".uno:SpacePara115\0001.15 lines\000"
            ".uno:SpacePara15\0001.5 lines\000"
            ".uno:SpacePara2\000Double\000"
            ".uno:ParagraphDialog\000Paragraph...\000";
        if(url==u".uno:InsertTable") return // native/swriter/InsertTable
            "@table2x2\0002 columns by 2 rows\000"
            "@table2x3\0002 columns by 3 rows\000"
            "@table3x2\0003 columns by 2 rows\000"
            "@table3x3\0003 columns by 3 rows\000"
            "@table4x3\0004 columns by 3 rows\000"
            "@table4x4\0004 columns by 4 rows\000"
            "@table5x5\0005 columns by 5 rows\000"
            ".uno:InsertTable\000Insert Table...\000";
        if(url==u".uno:XLineStyle") return // native/swriter/XLineStyle
            "@line0\000No Line\000"
            "@line1\000Solid\000"
            "@line2\000Dashed\000"
            "@dashList\000Dash Pattern...\000"
            ".uno:FormatLine\000Line Properties...\000";
        if(url==u".uno:LineEndStyle") return // native/swriter/LineEndStyle
            "@startList\000Start Marker...\000"
            "@endList\000End Marker...\000"
            "@removeStart\000Remove Start Marker\000"
            "@removeEnd\000Remove End Marker\000"
            ".uno:FormatLine\000Line and Arrow Styles...\000";
        if(url==u".uno:LineStyle") return // native/swriter/LineStyle
            "@stroke0\000None\000"
            "@stroke1\000Solid\000"
            "@stroke2\000Dotted\000"
            "@stroke3\000Dashed\000"
            "@stroke4\000Double\000"
            "@stroke5\000Thin Thick Small Gap\000"
            "@stroke6\000Thin Thick Medium Gap\000"
            "@stroke7\000Thin Thick Large Gap\000"
            "@stroke8\000Thick Thin Small Gap\000"
            "@stroke9\000Thick Thin Medium Gap\000"
            "@stroke10\000Thick Thin Large Gap\000"
            "@stroke11\000Embossed\000"
            "@stroke12\000Engraved\000"
            "@stroke13\000Outset\000"
            "@stroke14\000Inset\000"
            "@stroke15\000Fine Dashed\000"
            "@stroke16\000Double Thin\000"
            "@stroke17\000Dash Dot\000"
            "@stroke18\000Dash Dot Dot\000";
        if(url==u".uno:SetBorderStyle") return // native/swriter/SetBorderStyle
            "@tableClear\000No Borders\000"
            "@border1\000Outer Borders\000"
            "@border2\000All Borders\000"
            "@border4\000Left Border\000"
            "@border5\000Right Border\000"
            "@border6\000Top Border\000"
            "@border7\000Bottom Border\000"
            "@border10\000Top and Bottom\000"
            "@border11\000Left and Right\000";
        if(url==u".uno:FontworkAlignmentFloater") return // native/swriter/FontworkAlignmentFloater
            "@align0\000Left\000"
            "@align1\000Center\000"
            "@align2\000Right\000"
            "@align4\000Stretch Justify\000";
        if(url==u".uno:FontworkCharacterSpacingFloater") return // native/swriter/FontworkCharacterSpacingFloater
            "@space0\000Very Tight\000"
            "@space1\000Tight\000"
            "@space2\000Normal\000"
            "@space3\000Loose\000"
            "@space4\000Very Loose\000"
            "@space5\000Custom...\000"
            "@space6\000Enable Pair Kerning\000"
            "@space7\000Disable Pair Kerning\000";
        if(url==u".uno:ExtrusionDirectionFloater") return // native/swriter/ExtrusionDirectionFloater
            "@direction0\000Top left\000"
            "@direction1\000Top\000"
            "@direction2\000Top right\000"
            "@direction3\000Left\000"
            "@direction4\000None\000"
            "@direction5\000Right\000"
            "@direction6\000Bottom left\000"
            "@direction7\000Bottom\000"
            "@direction8\000Bottom right\000"
            "@direction9\000Perspective\000"
            "@direction10\000Parallel\000";
        if(url==u".uno:ExtrusionLightingFloater") return // native/swriter/ExtrusionLightingFloater
            "@lighting0\000Top left\000"
            "@lighting1\000Top\000"
            "@lighting2\000Top right\000"
            "@lighting3\000Left\000"
            "@lighting4\000Center\000"
            "@lighting5\000Right\000"
            "@lighting6\000Bottom left\000"
            "@lighting7\000Bottom\000"
            "@lighting8\000Bottom right\000"
            "@lighting9\000Bright\000"
            "@lighting10\000Normal\000"
            "@lighting11\000Dim\000";
        if(url==u".uno:ExtrusionSurfaceFloater") return // native/swriter/ExtrusionSurfaceFloater
            "@surface0\000Wire Frame\000"
            "@surface1\000Matte\000"
            "@surface2\000Plastic\000"
            "@surface3\000Metal\000"
            "@surface4\000Metal (MS compatible)\000";
        if(url==u".uno:ExtrusionDepthFloater") return // native/swriter/ExtrusionDepthFloater
            "@depth0\0000\000"
            "@depth1\00010 mm\000"
            "@depth2\00025 mm\000"
            "@depth3\00050 mm\000"
            "@depth4\000100 mm\000"
            "@depth5\0000.5 in\000"
            "@depth6\0001 in\000"
            "@depth7\0002 in\000"
            "@depth8\0004 in\000"
            "@depth9\000Infinity\000"
            "@depth10\000Custom...\000";
        if(url==u".uno:SaveAsMenu") return // native/swriter/SaveAsMenu
            ".uno:SaveAs\000Save As...\000"
            ".uno:ExportTo\000Export...\000"
            ".uno:SaveACopy\000Save a Copy...\000"
            ".uno:SaveAsTemplate\000Save as Template...\000"
            "|.uno:SaveAsRemote\000Save Remote...\000";
        if(url==u".uno:Underline") return // native/swriter/Underline
            "@underline0\000None\000"
            "@underline1\000Single\000"
            "@underline2\000Double\000"
            "@underline3\000Bold\000"
            "@underline4\000Dotted\000"
            "@underline5\000Bold Dotted\000"
            "@underline6\000Dash\000"
            "@underline7\000Long Dash\000"
            "@underline8\000Dash Dot\000"
            "@underline9\000Dash Dot Dot\000"
            "@underline10\000Wave\000"
            ".uno:FontEffectsDialog\000More Options...\000";
        if(url==u".uno:DefaultBullet") return // native/swriter/DefaultBullet
            "@documentBullets\000Document Bullets...\000"
            "@list1\000Preset 1\000"
            "@list2\000Preset 2\000"
            "@list3\000Preset 3\000"
            "@list4\000Preset 4\000"
            "@list5\000Preset 5\000"
            "@list6\000Preset 6\000"
            "@list7\000Preset 7\000"
            "@list8\000Preset 8\000"
            "@customList\000Customize...\000";
        if(url==u".uno:DefaultNumbering") return // native/swriter/DefaultNumbering
            "@list1\000Preset 1\000"
            "@list2\000Preset 2\000"
            "@list3\000Preset 3\000"
            "@list4\000Preset 4\000"
            "@list5\000Preset 5\000"
            "@list6\000Preset 6\000"
            "@list7\000Preset 7\000"
            "@list8\000Preset 8\000"
            "@customList\000Customize...\000";
        if(url==u".uno:ShowMultiplePages") return // native/swriter/ShowMultiplePages
            "@table1x1\0001 columns by 1 rows\000"
            "@table2x1\0002 columns by 1 rows\000"
            "@table3x1\0003 columns by 1 rows\000"
            "@table2x2\0002 columns by 2 rows\000"
            "@table3x2\0003 columns by 2 rows\000"
            "@table3x3\0003 columns by 3 rows\000"
            "@table4x4\0004 columns by 4 rows\000"
            ".uno:ShowMultiplePages\000More Pages...\000";
        if(url==u".uno:InsertSection") return // native/swriter/InsertSection
            "@columns1\0001 column\000"
            "@columns2\0002 columns\000"
            "@columns3\0003 columns\000"
            "@columns4\0004 columns\000"
            "@columns5\0005 columns\000"
            "@columns6\0006 columns\000"
            ".uno:InsertSection\000Insert Section...\000";
        if(url==u".uno:InsertFrameInteract") return // native/swriter/InsertFrameInteract
            "@columns1\0001 column\000"
            "@columns2\0002 columns\000"
            "@columns3\0003 columns\000"
            "@columns4\0004 columns\000"
            "@columns5\0005 columns\000"
            "@columns6\0006 columns\000"
            ".uno:InsertFrame\000Frame Properties...\000";
    }
    if(tools==scalcTools) {
        if(url==u".uno:RowOperations") return // modules/scalc/popupmenu/row_operations.xml
            ".uno:InsertRowsBefore\000Insert Rows Above\000"
            ".uno:InsertRowsAfter\000Insert Rows Below\000"
            ".uno:DeleteRows\000Delete Rows\000"
            "|.uno:RowHeight\000Row Height...\000"
            ".uno:SetOptimalRowHeight\000Optimal Row Height...\000"
            "|.uno:HideRow\000Hide Rows\000"
            ".uno:ShowRow\000Show Rows\000"
            "|.uno:InsertRowBreak\000Insert Row Break\000"
            ".uno:DeleteRowbreak\000Remove Row Break\000"
            "|.uno:FillUp\000Fill Up\000"
            ".uno:FillDown\000Fill Down\000"
            ".uno:FillLeft\000Fill Left\000"
            ".uno:FillRight\000Fill Right\000"
            ".uno:FillSeries\000Fill Series...\000"
            ".uno:RandomNumberGeneratorDialog\000Fill Random Number...\000"
            "|.uno:FreezePanesRow\000Freeze First Row\000";
        if(url==u".uno:ColumnOperations") return // modules/scalc/popupmenu/column_operations.xml
            ".uno:InsertColumnsBefore\000Insert Columns Before\000"
            ".uno:InsertColumnsAfter\000Insert Columns After\000"
            ".uno:DeleteColumns\000Delete Columns\000"
            "|.uno:ColumnWidth\000Column Width...\000"
            ".uno:SetOptimalColumnWidth\000Optimal Column Width...\000"
            "|.uno:HideColumn\000Hide Columns\000"
            ".uno:ShowColumn\000Show Columns\000"
            "|.uno:InsertColumnBreak\000Insert Column Break\000"
            ".uno:DeleteColumnbreak\000Remove Column Break\000"
            "|.uno:FillUp\000Fill Up\000"
            ".uno:FillDown\000Fill Down\000"
            ".uno:FillLeft\000Fill Left\000"
            ".uno:FillRight\000Fill Right\000"
            ".uno:FillSeries\000Fill Series...\000"
            ".uno:RandomNumberGeneratorDialog\000Fill Random Number...\000"
            "|.uno:FreezePanesColumn\000Freeze First Column\000";
        if(url==u".uno:ConditionalFormatMenu") return // modules/scalc/popupmenu/conditional.xml
            ".uno:ConditionalFormatConditionMenu\000Conditional Formatting: Condition\000"
            ".uno:ColorScaleFormatDialog\000Conditional Formatting: Color Scale\000"
            ".uno:DataBarFormatDialog\000Conditional Formatting: Data Bar\000"
            ".uno:IconSetFormatDialog\000Conditional Formatting: Icon Set\000"
            ".uno:CondDateFormatDialog\000Conditional Formatting: Date\000"
            "|.uno:ConditionalFormatManagerDialog\000Manage...\000";
        if(url==u".uno:ConditionalFormatConditionMenu") return // modules/scalc/popupmenu/conditional_easy.xml
            ".uno:ConditionalFormatEasy?FormatRule:short=2\000Greater than...\000"
            ".uno:ConditionalFormatEasy?FormatRule:short=1\000Less than...\000"
            ".uno:ConditionalFormatEasy?FormatRule:short=0\000Equals...\000"
            ".uno:ConditionalFormatEasy?FormatRule:short=6\000Between...\000"
            ".uno:ConditionalFormatEasy?FormatRule:short=23\000Containing text...\000"
            "|.uno:ConditionalFormatDialog\000Conditional Formatting: More Rules\000";
        if(url==u".uno:AnchorMenu") return // modules/scalc/popupmenu/anchor.xml
            ".uno:SetAnchorToCell\000Anchor: To Cell\000"
            ".uno:SetAnchorToCellResize\000Anchor: To Cell (resize with cell)\000"
            ".uno:SetAnchorToPage\000Anchor: To Page\000";
        if(url==u".uno:InsertCtrl") return // modules/scalc/toolbar/insertbar.xml
            ".uno:InsertSymbol\000Symbol\000"
            "|.uno:InsertGraphic\000Image...\000"
            ".uno:InsertAVMedia\000Media\000"
            ".uno:InsertObjectStarMath\000Formula Object...\000"
            ".uno:DrawChart\000Insert Chart\000"
            ".uno:InsertObject\000Insert OLE Object\000";
        if(url==u".uno:InsCellsCtrl") return // modules/scalc/toolbar/insertcellsbar.xml
            ".uno:InsertCellsDown\000Insert Cells Down\000"
            ".uno:InsertCellsRight\000Insert Cells Right\000"
            ".uno:InsertRowsBefore\000Insert Rows Above\000"
            ".uno:InsertRowsAfter\000Insert Rows Below\000"
            ".uno:InsertColumnsBefore\000Insert Columns Before\000"
            ".uno:InsertColumnsAfter\000Insert Columns After\000";
        if(url==u".uno:Config") return // modules/scalc/toolbar/formcontrols.xml
            ".uno:SelectObject\000Select\000"
            ".uno:SwitchControlDesignMode\000Toggle Design Mode\000"
            ".uno:UseWizards\000Form Control Wizards\000"
            ".uno:FormDesignTools\000Form Design\000"
            "|.uno:Label\000Label\000"
            ".uno:Edit\000Text Box\000"
            "|.uno:CheckBox\000Check Box\000"
            ".uno:RadioButton\000Option Button\000"
            "|.uno:ListBox\000List Box\000"
            ".uno:ComboBox\000Combo Box\000"
            "|.uno:Pushbutton\000Push Button\000"
            ".uno:Imagebutton\000Image Button\000"
            "|.uno:FormattedField\000Formatted Field\000"
            ".uno:DateField\000Date Field\000"
            "|.uno:NumericField\000Numerical Field\000"
            ".uno:GroupBox\000Group Box\000"
            "|.uno:TimeField\000Time Field\000"
            ".uno:CurrencyField\000Currency Field\000"
            "|.uno:PatternField\000Pattern Field\000"
            ".uno:Grid\000Table Control\000"
            ".uno:NavigationBar\000Navigation Bar\000"
            "|.uno:ImageControl\000Image Control\000"
            ".uno:FileControl\000File Selection\000"
            "|.uno:SpinButton\000Spin Button\000"
            ".uno:ScrollBar\000Scrollbar\000";
        if(url==u".uno:BasicShapes") return // modules/scalc/toolbar/basicshapes.xml
            ".uno:BasicShapes.rectangle\000Rectangle\000"
            ".uno:BasicShapes.round-rectangle\000Rectangle, Rounded\000"
            ".uno:BasicShapes.quadrat\000Square\000"
            ".uno:BasicShapes.round-quadrat\000Square, Rounded\000"
            ".uno:BasicShapes.parallelogram\000Parallelogram\000"
            ".uno:BasicShapes.trapezoid\000Trapezoid\000"
            "|.uno:BasicShapes.ellipse\000Ellipse\000"
            ".uno:BasicShapes.circle\000Circle\000"
            ".uno:BasicShapes.circle-pie\000Circle Pie\000"
            ".uno:CircleCut\000Circle Segment\000"
            ".uno:Arc\000Arc\000"
            ".uno:BasicShapes.block-arc\000Block Arc\000"
            "|.uno:BasicShapes.isosceles-triangle\000Isosceles Triangle\000"
            ".uno:BasicShapes.right-triangle\000Right Triangle\000"
            ".uno:BasicShapes.diamond\000Diamond\000"
            ".uno:BasicShapes.pentagon\000Pentagon\000"
            ".uno:BasicShapes.hexagon\000Hexagon\000"
            ".uno:BasicShapes.octagon\000Octagon\000"
            "|.uno:BasicShapes.can\000Cylinder\000"
            ".uno:BasicShapes.cube\000Cuboid\000"
            ".uno:BasicShapes.paper\000Folded Corner\000"
            ".uno:BasicShapes.cross\000Cross\000"
            ".uno:BasicShapes.frame\000Frame\000"
            ".uno:BasicShapes.ring\000Ring\000"
            "|.uno:BasicShapes.sinusoid\000Sinusoid\000";
        if(url==u".uno:SymbolShapes") return // modules/scalc/toolbar/symbolshapes.xml
            ".uno:SymbolShapes.smiley\000Smiley Face\000"
            ".uno:SymbolShapes.heart\000Heart\000"
            ".uno:SymbolShapes.sun\000Sun\000"
            ".uno:SymbolShapes.moon\000Moon\000"
            ".uno:SymbolShapes.cloud\000Cloud\000"
            ".uno:SymbolShapes.lightning\000Lightning Bolt\000"
            "|.uno:SymbolShapes.flower\000Flower\000"
            ".uno:SymbolShapes.forbidden\000Prohibited\000"
            ".uno:SymbolShapes.puzzle\000Puzzle\000"
            ".uno:SymbolShapes.quad-bevel\000Square Bevel\000"
            ".uno:SymbolShapes.octagon-bevel\000Octagon Bevel\000"
            ".uno:SymbolShapes.diamond-bevel\000Diamond Bevel\000"
            "|.uno:SymbolShapes.bracket-pair\000Double Bracket\000"
            ".uno:SymbolShapes.left-bracket\000Left Bracket\000"
            ".uno:SymbolShapes.right-bracket\000Right Bracket\000"
            ".uno:SymbolShapes.brace-pair\000Double Brace\000"
            ".uno:SymbolShapes.left-brace\000Left Brace\000"
            ".uno:SymbolShapes.right-brace\000Right Brace\000";
        if(url==u".uno:ArrowShapes") return // modules/scalc/toolbar/arrowshapes.xml
            ".uno:ArrowShapes.right-arrow\000Right Arrow\000"
            ".uno:ArrowShapes.left-arrow\000Left Arrow\000"
            ".uno:ArrowShapes.down-arrow\000Down Arrow\000"
            ".uno:ArrowShapes.up-arrow\000Up Arrow\000"
            ".uno:ArrowShapes.left-right-arrow\000Left and Right Arrow\000"
            ".uno:ArrowShapes.up-down-arrow\000Up and Down Arrow\000"
            "|.uno:ArrowShapes.circular-arrow\000Circular Arrow\000"
            ".uno:ArrowShapes.s-sharped-arrow\000S-shaped Arrow\000"
            ".uno:ArrowShapes.split-arrow\000Split Arrow\000"
            ".uno:ArrowShapes.split-round-arrow\000Right or Left Arrow\000"
            ".uno:ArrowShapes.quad-arrow\0004-way Arrow\000"
            ".uno:ArrowShapes.corner-right-arrow\000Corner Right Arrow\000"
            "|.uno:ArrowShapes.chevron\000Chevron\000"
            ".uno:ArrowShapes.pentagon-right\000Pentagon\000"
            ".uno:ArrowShapes.striped-right-arrow\000Striped Right Arrow\000"
            ".uno:ArrowShapes.up-right-down-arrow\000Up, Right and Down Arrow\000"
            ".uno:ArrowShapes.notched-right-arrow\000Notched Right Arrow\000"
            ".uno:ArrowShapes.up-right-arrow\000Up and Right Arrow\000"
            "|.uno:ArrowShapes.right-arrow-callout\000Right Arrow Callout\000"
            ".uno:ArrowShapes.left-arrow-callout\000Left Arrow Callout\000"
            ".uno:ArrowShapes.down-arrow-callout\000Down Arrow Callout\000"
            ".uno:ArrowShapes.up-arrow-callout\000Up Arrow Callout\000"
            ".uno:ArrowShapes.left-right-arrow-callout\000Left and Right Arrow Callout\000"
            ".uno:ArrowShapes.up-down-arrow-callout\000Up and Down Arrow Callout\000"
            "|.uno:ArrowShapes.quad-arrow-callout\0004-way Arrow Callout\000"
            ".uno:ArrowShapes.up-right-arrow-callout\000Up and Right Arrow Callout\000";
        if(url==u".uno:FlowChartShapes") return // modules/scalc/toolbar/flowchartshapes.xml
            ".uno:FlowChartShapes.flowchart-process\000Flowchart: Process\000"
            ".uno:FlowChartShapes.flowchart-alternate-process\000Flowchart: Alternate Process\000"
            ".uno:FlowChartShapes.flowchart-decision\000Flowchart: Decision\000"
            ".uno:FlowChartShapes.flowchart-data\000Flowchart: Data\000"
            ".uno:FlowChartShapes.flowchart-predefined-process\000Flowchart: Predefined Process\000"
            ".uno:FlowChartShapes.flowchart-internal-storage\000Flowchart: Internal Storage\000"
            "|.uno:FlowChartShapes.flowchart-document\000Flowchart: Document\000"
            ".uno:FlowChartShapes.flowchart-multidocument\000Flowchart: Multidocument\000"
            ".uno:FlowChartShapes.flowchart-terminator\000Flowchart: Terminator\000"
            ".uno:FlowChartShapes.flowchart-preparation\000Flowchart: Preparation\000"
            ".uno:FlowChartShapes.flowchart-manual-input\000Flowchart: Manual Input\000"
            ".uno:FlowChartShapes.flowchart-manual-operation\000Flowchart: Manual Operation\000"
            "|.uno:FlowChartShapes.flowchart-connector\000Flowchart: Connector\000"
            ".uno:FlowChartShapes.flowchart-off-page-connector\000Flowchart: Off-page Connector\000"
            ".uno:FlowChartShapes.flowchart-card\000Flowchart: Card\000"
            ".uno:FlowChartShapes.flowchart-punched-tape\000Flowchart: Punched Tape\000"
            ".uno:FlowChartShapes.flowchart-summing-junction\000Flowchart: Summing Junction\000"
            ".uno:FlowChartShapes.flowchart-or\000Flowchart: Or\000"
            "|.uno:FlowChartShapes.flowchart-collate\000Flowchart: Collate\000"
            ".uno:FlowChartShapes.flowchart-sort\000Flowchart: Sort\000"
            ".uno:FlowChartShapes.flowchart-extract\000Flowchart: Extract\000"
            ".uno:FlowChartShapes.flowchart-merge\000Flowchart: Merge\000"
            ".uno:FlowChartShapes.flowchart-stored-data\000Flowchart: Stored Data\000"
            ".uno:FlowChartShapes.flowchart-delay\000Flowchart: Delay\000"
            "|.uno:FlowChartShapes.flowchart-sequential-access\000Flowchart: Sequential Access\000"
            ".uno:FlowChartShapes.flowchart-magnetic-disk\000Flowchart: Magnetic Disc\000"
            ".uno:FlowChartShapes.flowchart-direct-access-storage\000Flowchart: Direct Access Storage\000"
            ".uno:FlowChartShapes.flowchart-display\000Flowchart: Display\000";
        if(url==u".uno:CalloutShapes") return // modules/scalc/toolbar/calloutshapes.xml
            ".uno:CalloutShapes.rectangular-callout\000Rectangular Callout\000"
            ".uno:CalloutShapes.round-rectangular-callout\000Rounded Rectangular Callout\000"
            ".uno:CalloutShapes.round-callout\000Round Callout\000"
            ".uno:CalloutShapes.cloud-callout\000Cloud\000"
            "|.uno:CalloutShapes.line-callout-1\000Line Callout 1\000"
            ".uno:CalloutShapes.line-callout-2\000Line Callout 2\000"
            ".uno:CalloutShapes.line-callout-3\000Line Callout 3\000";
        if(url==u".uno:StarShapes") return // modules/scalc/toolbar/starshapes.xml
            ".uno:StarShapes.star4\0004-Point Star\000"
            ".uno:StarShapes.star5\0005-Point Star\000"
            ".uno:StarShapes.star6\0006-Point Star\000"
            ".uno:StarShapes.star8\0008-Point Star\000"
            ".uno:StarShapes.star12\00012-Point Star\000"
            ".uno:StarShapes.star24\00024-Point Star\000"
            "|.uno:StarShapes.bang\000Explosion\000"
            ".uno:StarShapes.vertical-scroll\000Vertical Scroll\000"
            ".uno:StarShapes.horizontal-scroll\000Horizontal Scroll\000"
            ".uno:StarShapes.signet\000Signet\000"
            ".uno:StarShapes.doorplate\000Doorplate\000"
            ".uno:StarShapes.concave-star6\0006-Point Star, Concave\000";
        if(url==u".uno:ArrowsToolbox") return // modules/scalc/toolbar/arrowsbar.xml
            ".uno:LineArrowEnd\000Line Ends with Arrow\000"
            ".uno:LineCircleArrow\000Line with Circle/Arrow\000"
            ".uno:LineSquareArrow\000Line with Square/Arrow\000"
            ".uno:LineArrows\000Line with Arrows\000"
            "|.uno:LineArrowStart\000Line Starts with Arrow\000"
            ".uno:LineArrowCircle\000Line with Arrow/Circle\000"
            ".uno:LineArrowSquare\000Line with Arrow/Square\000"
            ".uno:Line\000Line\000"
            "|.uno:MeasureLine\000Dimension Line\000"
            ".uno:Line_Diagonal\000Line (45 degrees)\000";
        if(url==u".uno:LineToolbox") return // modules/scalc/toolbar/linesbar.xml
            ".uno:BezierFill\000Curve, Filled\000"
            ".uno:Polygon\000Polygon, Filled\000"
            ".uno:Polygon_Diagonal\000Polygon (45 degrees), Filled\000"
            ".uno:Freeline\000Freeform Line, Filled\000"
            "|.uno:Bezier_Unfilled\000Curve\000"
            ".uno:Polygon_Unfilled\000Polygon\000"
            ".uno:Polygon_Diagonal_Unfilled\000Polygon (45 degrees)\000"
            ".uno:Freeline_Unfilled\000Freeform Line\000";
        if(url==u".uno:ConnectorToolbox") return // modules/scalc/toolbar/connectorsbar.xml
            ".uno:ConnectorArrowEnd\000Connector Ends with Arrow\000"
            ".uno:ConnectorLineArrowEnd\000Straight Connector ends with Arrow\000"
            ".uno:ConnectorCurveArrowEnd\000Curved Connector Ends with Arrow\000"
            ".uno:ConnectorLinesArrowEnd\000Line Connector Ends with Arrow\000"
            "|.uno:Connector\000Connector\000"
            ".uno:ConnectorLine\000Straight Connector\000"
            ".uno:ConnectorCurve\000Curved Connector\000"
            ".uno:ConnectorLines\000Line Connector\000"
            "|.uno:ConnectorArrows\000Connector with Arrows\000"
            ".uno:ConnectorLineArrows\000Straight Connector with Arrows\000"
            ".uno:ConnectorCurveArrows\000Curved Connector with Arrows\000"
            ".uno:ConnectorLinesArrows\000Line Connector with Arrows\000";
        if(url==u".uno:ObjectAlign") return // modules/scalc/toolbar/alignmentbar.xml
            ".uno:ObjectAlignLeft\000Left\000"
            ".uno:AlignCenter\000Centered\000"
            ".uno:ObjectAlignRight\000Right\000"
            "|.uno:AlignUp\000Top\000"
            ".uno:AlignMiddle\000Middle\000"
            ".uno:AlignDown\000Bottom\000";
        if(url==u".uno:FontworkShapeType") return // modules/scalc/toolbar/fontworkshapetype.xml
            ".uno:FontworkShapeType.fontwork-plain-text\000Plain Text\000"
            ".uno:FontworkShapeType.fontwork-wave\000Wave\000"
            ".uno:FontworkShapeType.fontwork-inflate\000Inflate\000"
            ".uno:FontworkShapeType.fontwork-stop\000Stop\000"
            ".uno:FontworkShapeType.fontwork-curve-up\000Curve Up\000"
            ".uno:FontworkShapeType.fontwork-curve-down\000Curve Down\000"
            "|.uno:FontworkShapeType.fontwork-triangle-up\000Triangle Up\000"
            ".uno:FontworkShapeType.fontwork-triangle-down\000Triangle Down\000"
            ".uno:FontworkShapeType.fontwork-fade-right\000Fade Right\000"
            ".uno:FontworkShapeType.fontwork-fade-left\000Fade Left\000"
            ".uno:FontworkShapeType.fontwork-fade-up\000Fade Up\000"
            ".uno:FontworkShapeType.fontwork-fade-down\000Fade Down\000"
            "|.uno:FontworkShapeType.fontwork-slant-up\000Slant Up\000"
            ".uno:FontworkShapeType.fontwork-slant-down\000Slant Down\000"
            ".uno:FontworkShapeType.fontwork-fade-up-and-right\000Fade Up and Right\000"
            ".uno:FontworkShapeType.fontwork-fade-up-and-left\000Fade Up and Left\000"
            ".uno:FontworkShapeType.fontwork-chevron-up\000Chevron Up\000"
            ".uno:FontworkShapeType.fontwork-chevron-down\000Chevron Down\000"
            "|.uno:FontworkShapeType.fontwork-arch-up-curve\000Arch Up (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-down-curve\000Arch Down (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-left-curve\000Arch Left (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-right-curve\000Arch Right (Curve)\000"
            ".uno:FontworkShapeType.fontwork-circle-curve\000Circle (Curve)\000"
            ".uno:FontworkShapeType.fontwork-open-circle-curve\000Open Circle (Curve)\000"
            "|.uno:FontworkShapeType.fontwork-arch-up-pour\000Arch Up (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-down-pour\000Arch Down (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-left-pour\000Arch Left (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-right-pour\000Arch Right (Pour)\000"
            ".uno:FontworkShapeType.fontwork-circle-pour\000Circle (Pour)\000"
            ".uno:FontworkShapeType.fontwork-open-circle-pour\000Open Circle (Pour)\000";
        if(url==u".uno:GraphicFilterToolbox") return // modules/scalc/toolbar/graffilterbar.xml
            ".uno:GraphicFilterInvert\000Invert\000"
            ".uno:GraphicFilterSmooth\000Smooth\000"
            ".uno:GraphicFilterSharpen\000Sharpen\000"
            ".uno:GraphicFilterRemoveNoise\000Remove Noise\000"
            "|.uno:GraphicFilterSolarize\000Solarization\000"
            ".uno:GraphicFilterSepia\000Aging\000"
            ".uno:GraphicFilterPoster\000Posterize\000"
            ".uno:GraphicFilterPopart\000Pop Art\000"
            "|.uno:GraphicFilterSobel\000Charcoal Sketch\000"
            ".uno:GraphicFilterRelief\000Relief\000"
            ".uno:GraphicFilterMosaic\000Mosaic\000";
        if(url==u".uno:SetBorderStyle") return // native/scalc/SetBorderStyle
            "@border0\000No Borders\000"
            "@border1\000Outer Borders\000"
            "@border2\000All Borders\000"
            "@border3\000Both Diagonals\000"
            "@border4\000Left Border\000"
            "@border5\000Right Border\000"
            "@border6\000Top Border\000"
            "@border7\000Bottom Border\000"
            "@border8\000Diagonal Down\000"
            "@border9\000Diagonal Up\000"
            "@border10\000Top and Bottom\000"
            "@border11\000Left and Right\000";
        if(url==u".uno:LineStyle") return // native/scalc/LineStyle
            "@stroke0\000None\000"
            "@stroke1\000Solid\000"
            "@stroke2\000Dotted\000"
            "@stroke3\000Dashed\000"
            "@stroke4\000Double\000"
            "@stroke5\000Thin Thick Small Gap\000"
            "@stroke6\000Thin Thick Medium Gap\000"
            "@stroke7\000Thin Thick Large Gap\000"
            "@stroke8\000Thick Thin Small Gap\000"
            "@stroke9\000Thick Thin Medium Gap\000"
            "@stroke10\000Thick Thin Large Gap\000"
            "@stroke11\000Embossed\000"
            "@stroke12\000Engraved\000"
            "@stroke13\000Outset\000"
            "@stroke14\000Inset\000"
            "@stroke15\000Fine Dashed\000"
            "@stroke16\000Double Thin\000"
            "@stroke17\000Dash Dot\000"
            "@stroke18\000Dash Dot Dot\000";
        if(url==u".uno:XLineStyle") return // native/scalc/XLineStyle
            "@line0\000No Line\000"
            "@line1\000Solid\000"
            "@line2\000Dashed\000"
            "@dashList\000Dash Pattern...\000"
            ".uno:FormatLine\000Line Properties...\000";
        if(url==u".uno:LineEndStyle") return // native/scalc/LineEndStyle
            "@startList\000Start Marker...\000"
            "@endList\000End Marker...\000"
            "@removeStart\000Remove Start Marker\000"
            "@removeEnd\000Remove End Marker\000"
            ".uno:FormatLine\000Line and Arrow Styles...\000";
        if(url==u".uno:LineSpacing") return // native/scalc/LineSpacing
            ".uno:SpacePara1\000Single\000"
            ".uno:SpacePara115\0001.15 lines\000"
            ".uno:SpacePara15\0001.5 lines\000"
            ".uno:SpacePara2\000Double\000"
            ".uno:ParagraphDialog\000Paragraph...\000";
        if(url==u".uno:FontworkAlignmentFloater") return // native/scalc/FontworkAlignmentFloater
            "@align0\000Left\000"
            "@align1\000Center\000"
            "@align2\000Right\000"
            "@align4\000Stretch Justify\000";
        if(url==u".uno:FontworkCharacterSpacingFloater") return // native/scalc/FontworkCharacterSpacingFloater
            "@space0\000Very Tight\000"
            "@space1\000Tight\000"
            "@space2\000Normal\000"
            "@space3\000Loose\000"
            "@space4\000Very Loose\000"
            "@space5\000Custom...\000"
            "@space6\000Enable Pair Kerning\000"
            "@space7\000Disable Pair Kerning\000";
        if(url==u".uno:ExtrusionDirectionFloater") return // native/scalc/ExtrusionDirectionFloater
            "@direction0\000Top left\000"
            "@direction1\000Top\000"
            "@direction2\000Top right\000"
            "@direction3\000Left\000"
            "@direction4\000None\000"
            "@direction5\000Right\000"
            "@direction6\000Bottom left\000"
            "@direction7\000Bottom\000"
            "@direction8\000Bottom right\000"
            "@direction9\000Perspective\000"
            "@direction10\000Parallel\000";
        if(url==u".uno:ExtrusionLightingFloater") return // native/scalc/ExtrusionLightingFloater
            "@lighting0\000Top left\000"
            "@lighting1\000Top\000"
            "@lighting2\000Top right\000"
            "@lighting3\000Left\000"
            "@lighting4\000Center\000"
            "@lighting5\000Right\000"
            "@lighting6\000Bottom left\000"
            "@lighting7\000Bottom\000"
            "@lighting8\000Bottom right\000"
            "@lighting9\000Bright\000"
            "@lighting10\000Normal\000"
            "@lighting11\000Dim\000";
        if(url==u".uno:ExtrusionSurfaceFloater") return // native/scalc/ExtrusionSurfaceFloater
            "@surface0\000Wire Frame\000"
            "@surface1\000Matte\000"
            "@surface2\000Plastic\000"
            "@surface3\000Metal\000"
            "@surface4\000Metal (MS compatible)\000";
        if(url==u".uno:ExtrusionDepthFloater") return // native/scalc/ExtrusionDepthFloater
            "@depth0\0000\000"
            "@depth1\00010 mm\000"
            "@depth2\00025 mm\000"
            "@depth3\00050 mm\000"
            "@depth4\000100 mm\000"
            "@depth5\0000.5 in\000"
            "@depth6\0001 in\000"
            "@depth7\0002 in\000"
            "@depth8\0004 in\000"
            "@depth9\000Infinity\000"
            "@depth10\000Custom...\000";
        if(url==u".uno:SaveAsMenu") return // native/scalc/SaveAsMenu
            ".uno:SaveAs\000Save As...\000"
            ".uno:ExportTo\000Export...\000"
            ".uno:SaveACopy\000Save a Copy...\000"
            ".uno:SaveAsTemplate\000Save as Template...\000"
            "|.uno:SaveAsRemote\000Save Remote...\000";
        if(url==u".uno:Underline") return // native/scalc/Underline
            "@underline0\000None\000"
            "@underline1\000Single\000"
            "@underline2\000Double\000"
            "@underline3\000Bold\000"
            "@underline4\000Dotted\000"
            "@underline5\000Bold Dotted\000"
            "@underline6\000Dash\000"
            "@underline7\000Long Dash\000"
            "@underline8\000Dash Dot\000"
            "@underline9\000Dash Dot Dot\000"
            "@underline10\000Wave\000"
            ".uno:FontEffectsDialog\000More Options...\000";
    }
    if(tools==sdrawTools) {
        if(url==u".uno:BasicShapes") return // modules/sdraw/toolbar/basicshapes.xml
            ".uno:BasicShapes.rectangle\000Rectangle\000"
            ".uno:BasicShapes.round-rectangle\000Rectangle, Rounded\000"
            ".uno:BasicShapes.quadrat\000Square\000"
            ".uno:BasicShapes.round-quadrat\000Square, Rounded\000"
            ".uno:BasicShapes.parallelogram\000Parallelogram\000"
            ".uno:BasicShapes.trapezoid\000Trapezoid\000"
            "|.uno:BasicShapes.ellipse\000Ellipse\000"
            ".uno:BasicShapes.circle\000Circle\000"
            ".uno:BasicShapes.circle-pie\000Circle Pie\000"
            ".uno:CircleCut\000Circle Segment\000"
            ".uno:Arc\000Arc\000"
            ".uno:BasicShapes.block-arc\000Block Arc\000"
            "|.uno:BasicShapes.isosceles-triangle\000Isosceles Triangle\000"
            ".uno:BasicShapes.right-triangle\000Right Triangle\000"
            ".uno:BasicShapes.diamond\000Diamond\000"
            ".uno:BasicShapes.pentagon\000Pentagon\000"
            ".uno:BasicShapes.hexagon\000Hexagon\000"
            ".uno:BasicShapes.octagon\000Octagon\000"
            "|.uno:BasicShapes.can\000Cylinder\000"
            ".uno:BasicShapes.cube\000Cuboid\000"
            ".uno:BasicShapes.paper\000Folded Corner\000"
            ".uno:BasicShapes.cross\000Cross\000"
            ".uno:BasicShapes.frame\000Frame\000"
            ".uno:BasicShapes.ring\000Ring\000"
            "|.uno:BasicShapes.sinusoid\000Sinusoid\000";
        if(url==u".uno:SymbolShapes") return // modules/sdraw/toolbar/symbolshapes.xml
            ".uno:SymbolShapes.smiley\000Smiley Face\000"
            ".uno:SymbolShapes.heart\000Heart\000"
            ".uno:SymbolShapes.sun\000Sun\000"
            ".uno:SymbolShapes.moon\000Moon\000"
            ".uno:SymbolShapes.cloud\000Cloud\000"
            ".uno:SymbolShapes.lightning\000Lightning Bolt\000"
            "|.uno:SymbolShapes.flower\000Flower\000"
            ".uno:SymbolShapes.forbidden\000Prohibited\000"
            ".uno:SymbolShapes.puzzle\000Puzzle\000"
            ".uno:SymbolShapes.quad-bevel\000Square Bevel\000"
            ".uno:SymbolShapes.octagon-bevel\000Octagon Bevel\000"
            ".uno:SymbolShapes.diamond-bevel\000Diamond Bevel\000"
            "|.uno:SymbolShapes.bracket-pair\000Double Bracket\000"
            ".uno:SymbolShapes.left-bracket\000Left Bracket\000"
            ".uno:SymbolShapes.right-bracket\000Right Bracket\000"
            ".uno:SymbolShapes.brace-pair\000Double Brace\000"
            ".uno:SymbolShapes.left-brace\000Left Brace\000"
            ".uno:SymbolShapes.right-brace\000Right Brace\000";
        if(url==u".uno:ArrowShapes") return // modules/sdraw/toolbar/arrowshapes.xml
            ".uno:ArrowShapes.right-arrow\000Right Arrow\000"
            ".uno:ArrowShapes.left-arrow\000Left Arrow\000"
            ".uno:ArrowShapes.down-arrow\000Down Arrow\000"
            ".uno:ArrowShapes.up-arrow\000Up Arrow\000"
            ".uno:ArrowShapes.left-right-arrow\000Left and Right Arrow\000"
            ".uno:ArrowShapes.up-down-arrow\000Up and Down Arrow\000"
            "|.uno:ArrowShapes.circular-arrow\000Circular Arrow\000"
            ".uno:ArrowShapes.s-sharped-arrow\000S-shaped Arrow\000"
            ".uno:ArrowShapes.split-arrow\000Split Arrow\000"
            ".uno:ArrowShapes.split-round-arrow\000Right or Left Arrow\000"
            ".uno:ArrowShapes.quad-arrow\0004-way Arrow\000"
            ".uno:ArrowShapes.corner-right-arrow\000Corner Right Arrow\000"
            "|.uno:ArrowShapes.chevron\000Chevron\000"
            ".uno:ArrowShapes.pentagon-right\000Pentagon\000"
            ".uno:ArrowShapes.striped-right-arrow\000Striped Right Arrow\000"
            ".uno:ArrowShapes.up-right-down-arrow\000Up, Right and Down Arrow\000"
            ".uno:ArrowShapes.notched-right-arrow\000Notched Right Arrow\000"
            ".uno:ArrowShapes.up-right-arrow\000Up and Right Arrow\000"
            "|.uno:ArrowShapes.right-arrow-callout\000Right Arrow Callout\000"
            ".uno:ArrowShapes.left-arrow-callout\000Left Arrow Callout\000"
            ".uno:ArrowShapes.down-arrow-callout\000Down Arrow Callout\000"
            ".uno:ArrowShapes.up-arrow-callout\000Up Arrow Callout\000"
            ".uno:ArrowShapes.left-right-arrow-callout\000Left and Right Arrow Callout\000"
            ".uno:ArrowShapes.up-down-arrow-callout\000Up and Down Arrow Callout\000"
            "|.uno:ArrowShapes.quad-arrow-callout\0004-way Arrow Callout\000"
            ".uno:ArrowShapes.up-right-arrow-callout\000Up and Right Arrow Callout\000";
        if(url==u".uno:FlowChartShapes") return // modules/sdraw/toolbar/flowchartshapes.xml
            ".uno:FlowChartShapes.flowchart-process\000Flowchart: Process\000"
            ".uno:FlowChartShapes.flowchart-alternate-process\000Flowchart: Alternate Process\000"
            ".uno:FlowChartShapes.flowchart-decision\000Flowchart: Decision\000"
            ".uno:FlowChartShapes.flowchart-data\000Flowchart: Data\000"
            ".uno:FlowChartShapes.flowchart-predefined-process\000Flowchart: Predefined Process\000"
            ".uno:FlowChartShapes.flowchart-internal-storage\000Flowchart: Internal Storage\000"
            "|.uno:FlowChartShapes.flowchart-document\000Flowchart: Document\000"
            ".uno:FlowChartShapes.flowchart-multidocument\000Flowchart: Multidocument\000"
            ".uno:FlowChartShapes.flowchart-terminator\000Flowchart: Terminator\000"
            ".uno:FlowChartShapes.flowchart-preparation\000Flowchart: Preparation\000"
            ".uno:FlowChartShapes.flowchart-manual-input\000Flowchart: Manual Input\000"
            ".uno:FlowChartShapes.flowchart-manual-operation\000Flowchart: Manual Operation\000"
            "|.uno:FlowChartShapes.flowchart-connector\000Flowchart: Connector\000"
            ".uno:FlowChartShapes.flowchart-off-page-connector\000Flowchart: Off-page Connector\000"
            ".uno:FlowChartShapes.flowchart-card\000Flowchart: Card\000"
            ".uno:FlowChartShapes.flowchart-punched-tape\000Flowchart: Punched Tape\000"
            ".uno:FlowChartShapes.flowchart-summing-junction\000Flowchart: Summing Junction\000"
            ".uno:FlowChartShapes.flowchart-or\000Flowchart: Or\000"
            "|.uno:FlowChartShapes.flowchart-collate\000Flowchart: Collate\000"
            ".uno:FlowChartShapes.flowchart-sort\000Flowchart: Sort\000"
            ".uno:FlowChartShapes.flowchart-extract\000Flowchart: Extract\000"
            ".uno:FlowChartShapes.flowchart-merge\000Flowchart: Merge\000"
            ".uno:FlowChartShapes.flowchart-stored-data\000Flowchart: Stored Data\000"
            ".uno:FlowChartShapes.flowchart-delay\000Flowchart: Delay\000"
            "|.uno:FlowChartShapes.flowchart-sequential-access\000Flowchart: Sequential Access\000"
            ".uno:FlowChartShapes.flowchart-magnetic-disk\000Flowchart: Magnetic Disc\000"
            ".uno:FlowChartShapes.flowchart-direct-access-storage\000Flowchart: Direct Access Storage\000"
            ".uno:FlowChartShapes.flowchart-display\000Flowchart: Display\000";
        if(url==u".uno:CalloutShapes") return // modules/sdraw/toolbar/calloutshapes.xml
            ".uno:CalloutShapes.rectangular-callout\000Rectangular Callout\000"
            ".uno:CalloutShapes.round-rectangular-callout\000Rounded Rectangular Callout\000"
            ".uno:CalloutShapes.round-callout\000Round Callout\000"
            ".uno:CalloutShapes.cloud-callout\000Cloud\000"
            "|.uno:CalloutShapes.line-callout-1\000Line Callout 1\000"
            ".uno:CalloutShapes.line-callout-2\000Line Callout 2\000"
            ".uno:CalloutShapes.line-callout-3\000Line Callout 3\000";
        if(url==u".uno:StarShapes") return // modules/sdraw/toolbar/starshapes.xml
            ".uno:StarShapes.star4\0004-Point Star\000"
            ".uno:StarShapes.star5\0005-Point Star\000"
            ".uno:StarShapes.star6\0006-Point Star\000"
            ".uno:StarShapes.star8\0008-Point Star\000"
            ".uno:StarShapes.star12\00012-Point Star\000"
            ".uno:StarShapes.star24\00024-Point Star\000"
            "|.uno:StarShapes.bang\000Explosion\000"
            ".uno:StarShapes.vertical-scroll\000Vertical Scroll\000"
            ".uno:StarShapes.horizontal-scroll\000Horizontal Scroll\000"
            ".uno:StarShapes.signet\000Signet\000"
            ".uno:StarShapes.doorplate\000Doorplate\000"
            ".uno:StarShapes.concave-star6\0006-Point Star, Concave\000";
        if(url==u".uno:ArrowsToolbox") return // modules/sdraw/toolbar/arrowsbar.xml
            ".uno:LineArrowEnd\000Line Ends with Arrow\000"
            ".uno:LineCircleArrow\000Line with Circle/Arrow\000"
            ".uno:LineSquareArrow\000Line with Square/Arrow\000"
            ".uno:LineArrows\000Line with Arrows\000"
            "|.uno:LineArrowStart\000Line Starts with Arrow\000"
            ".uno:LineArrowCircle\000Line with Arrow/Circle\000"
            ".uno:LineArrowSquare\000Line with Arrow/Square\000"
            ".uno:Line\000Line\000"
            "|.uno:MeasureLine\000Dimension Line\000"
            ".uno:Line_Diagonal\000Line (45 degrees)\000";
        if(url==u".uno:LineToolbox") return // modules/sdraw/toolbar/linesbar.xml
            ".uno:BezierFill\000Curve, Filled\000"
            ".uno:Polygon\000Polygon, Filled\000"
            ".uno:Polygon_Diagonal\000Polygon (45 degrees), Filled\000"
            ".uno:Freeline\000Freeform Line, Filled\000"
            "|.uno:Bezier_Unfilled\000Curve\000"
            ".uno:Polygon_Unfilled\000Polygon\000"
            ".uno:Polygon_Diagonal_Unfilled\000Polygon (45 degrees)\000"
            ".uno:Freeline_Unfilled\000Freeform Line\000";
        if(url==u".uno:ConnectorToolbox") return // modules/sdraw/toolbar/connectorsbar.xml
            ".uno:ConnectorArrowEnd\000Connector Ends with Arrow\000"
            ".uno:ConnectorLineArrowEnd\000Straight Connector ends with Arrow\000"
            ".uno:ConnectorCurveArrowEnd\000Curved Connector Ends with Arrow\000"
            ".uno:ConnectorLinesArrowEnd\000Line Connector Ends with Arrow\000"
            "|.uno:Connector\000Connector\000"
            ".uno:ConnectorLine\000Straight Connector\000"
            ".uno:ConnectorCurve\000Curved Connector\000"
            ".uno:ConnectorLines\000Line Connector\000"
            "|.uno:ConnectorArrows\000Connector with Arrows\000"
            ".uno:ConnectorLineArrows\000Straight Connector with Arrows\000"
            ".uno:ConnectorCurveArrows\000Curved Connector with Arrows\000"
            ".uno:ConnectorLinesArrows\000Line Connector with Arrows\000";
        if(url==u".uno:Objects3DToolbox") return // modules/sdraw/toolbar/3dobjectsbar.xml
            ".uno:Cube\000Cube\000"
            ".uno:Sphere\000Sphere\000"
            ".uno:Cylinder\000Cylinder\000"
            ".uno:Cone\000Cone\000"
            "|.uno:Cyramid\000Pyramid\000"
            ".uno:Torus\000Torus\000"
            ".uno:Shell3D\000Shell\000"
            ".uno:HalfSphere\000Half-Sphere\000";
        if(url==u".uno:AdvancedMode") return // modules/sdraw/toolbar/choosemodebar.xml
            ".uno:ToggleObjectRotateMode\000Rotate\000"
            ".uno:Mirror\000Flip\000"
            ".uno:ConvertInto3DLathe\000In 3D Rotation Object\000"
            ".uno:CrookRotate\000Set in Circle (perspective)\000"
            "|.uno:CrookSlant\000Set to circle (slant)\000"
            ".uno:Shear\000Distort\000"
            ".uno:InteractiveTransparence\000Transparency tool\000"
            ".uno:InteractiveGradient\000Gradient tool\000";
        if(url==u".uno:ObjectPosition") return // modules/sdraw/toolbar/positionbar.xml
            ".uno:BringToFront\000Bring to Front\000"
            ".uno:Forward\000Forward One\000"
            ".uno:Backward\000Backward One\000"
            ".uno:SendToBack\000Send to Back\000"
            "|.uno:BeforeObject\000In Front of Object\000"
            ".uno:BehindObject\000Behind Object\000"
            "|.uno:ReverseOrder\000Reverse\000";
        if(url==u".uno:ObjectAlign") return // modules/sdraw/toolbar/alignmentbar.xml
            ".uno:ObjectAlignLeft\000Left\000"
            ".uno:AlignCenter\000Centered\000"
            ".uno:ObjectAlignRight\000Right\000"
            "|.uno:AlignUp\000Top\000"
            ".uno:AlignMiddle\000Middle\000"
            ".uno:AlignDown\000Bottom\000"
            ".uno:AlignOnPage\000Center on Page\000";
        if(url==u".uno:DistributeSelection") return // modules/sdraw/toolbar/distributebar.xml
            ".uno:DistributeHorzLeft\000Distribute Horizontally Left\000"
            ".uno:DistributeHorzCenter\000Distribute Horizontally Center\000"
            ".uno:DistributeHorzDistance\000Distribute Horizontally Spacing\000"
            ".uno:DistributeHorzRight\000Distribute Horizontally Right\000"
            "|.uno:DistributeVertTop\000Distribute Vertically Top\000"
            ".uno:DistributeVertCenter\000Distribute Vertically Center\000"
            ".uno:DistributeVertDistance\000Distribute Vertically Spacing\000"
            ".uno:DistributeVertBottom\000Distribute Vertically Bottom\000";
        if(url==u".uno:OptimizeTable") return // modules/sdraw/toolbar/optimizetablebar.xml
            ".uno:SetMinimalRowHeight\000Minimal Row Height\000"
            ".uno:SetMinimalColumnWidth\000Minimal Column Width\000"
            ".uno:SetOptimalRowHeight\000Optimal Row Height\000"
            ".uno:SetOptimalColumnWidth\000Optimal Column Width\000"
            ".uno:DistributeRows\000Distribute Rows Evenly\000"
            ".uno:DistributeColumns\000Distribute Columns Evenly\000";
        if(url==u".uno:FontworkShapeType") return // modules/sdraw/toolbar/fontworkshapetype.xml
            ".uno:FontworkShapeType.fontwork-plain-text\000Plain Text\000"
            ".uno:FontworkShapeType.fontwork-wave\000Wave\000"
            ".uno:FontworkShapeType.fontwork-inflate\000Inflate\000"
            ".uno:FontworkShapeType.fontwork-stop\000Stop\000"
            ".uno:FontworkShapeType.fontwork-curve-up\000Curve Up\000"
            ".uno:FontworkShapeType.fontwork-curve-down\000Curve Down\000"
            "|.uno:FontworkShapeType.fontwork-triangle-up\000Triangle Up\000"
            ".uno:FontworkShapeType.fontwork-triangle-down\000Triangle Down\000"
            ".uno:FontworkShapeType.fontwork-fade-right\000Fade Right\000"
            ".uno:FontworkShapeType.fontwork-fade-left\000Fade Left\000"
            ".uno:FontworkShapeType.fontwork-fade-up\000Fade Up\000"
            ".uno:FontworkShapeType.fontwork-fade-down\000Fade Down\000"
            "|.uno:FontworkShapeType.fontwork-slant-up\000Slant Up\000"
            ".uno:FontworkShapeType.fontwork-slant-down\000Slant Down\000"
            ".uno:FontworkShapeType.fontwork-fade-up-and-right\000Fade Up and Right\000"
            ".uno:FontworkShapeType.fontwork-fade-up-and-left\000Fade Up and Left\000"
            ".uno:FontworkShapeType.fontwork-chevron-up\000Chevron Up\000"
            ".uno:FontworkShapeType.fontwork-chevron-down\000Chevron Down\000"
            "|.uno:FontworkShapeType.fontwork-arch-up-curve\000Arch Up (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-down-curve\000Arch Down (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-left-curve\000Arch Left (Curve)\000"
            ".uno:FontworkShapeType.fontwork-arch-right-curve\000Arch Right (Curve)\000"
            ".uno:FontworkShapeType.fontwork-circle-curve\000Circle (Curve)\000"
            ".uno:FontworkShapeType.fontwork-open-circle-curve\000Open Circle (Curve)\000"
            "|.uno:FontworkShapeType.fontwork-arch-up-pour\000Arch Up (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-down-pour\000Arch Down (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-left-pour\000Arch Left (Pour)\000"
            ".uno:FontworkShapeType.fontwork-arch-right-pour\000Arch Right (Pour)\000"
            ".uno:FontworkShapeType.fontwork-circle-pour\000Circle (Pour)\000"
            ".uno:FontworkShapeType.fontwork-open-circle-pour\000Open Circle (Pour)\000";
        if(url==u".uno:GraphicFilterToolbox") return // modules/sdraw/toolbar/graffilterbar.xml
            ".uno:GraphicFilterInvert\000Invert\000"
            ".uno:GraphicFilterSmooth\000Smooth\000"
            ".uno:GraphicFilterSharpen\000Sharpen\000"
            ".uno:GraphicFilterRemoveNoise\000Remove Noise\000"
            "|.uno:GraphicFilterSolarize\000Solarization\000"
            ".uno:GraphicFilterSepia\000Aging\000"
            ".uno:GraphicFilterPoster\000Posterize\000"
            ".uno:GraphicFilterPopart\000Pop Art\000"
            "|.uno:GraphicFilterSobel\000Charcoal Sketch\000"
            ".uno:GraphicFilterRelief\000Relief\000"
            ".uno:GraphicFilterMosaic\000Mosaic\000";
        if(url==u".uno:XLineStyle") return // native/sdraw/XLineStyle
            "@line0\000No Line\000"
            "@line1\000Solid\000"
            "@line2\000Dashed\000"
            "@dashList\000Dash Pattern...\000"
            ".uno:FormatLine\000Line Properties...\000";
        if(url==u".uno:LineEndStyle") return // native/sdraw/LineEndStyle
            "@startList\000Start Marker...\000"
            "@endList\000End Marker...\000"
            "@removeStart\000Remove Start Marker\000"
            "@removeEnd\000Remove End Marker\000"
            ".uno:FormatLine\000Line and Arrow Styles...\000";
        if(url==u".uno:FillStyle") return // native/sdraw/FillStyle
            "@fill0\000None\000"
            "@fill1\000Solid\000"
            "@fill2\000Gradient\000"
            "@fill3\000Hatch\000"
            "@fill4\000Bitmap\000"
            ".uno:FormatArea\000Area Properties...\000";
        if(url==u".uno:LineSpacing") return // native/sdraw/LineSpacing
            ".uno:SpacePara1\000Single\000"
            ".uno:SpacePara115\0001.15 lines\000"
            ".uno:SpacePara15\0001.5 lines\000"
            ".uno:SpacePara2\000Double\000"
            ".uno:ParagraphDialog\000Paragraph...\000";
        if(url==u".uno:LineStyle") return // native/sdraw/LineStyle
            "@stroke0\000None\000"
            "@stroke1\000Solid\000"
            "@stroke2\000Dotted\000"
            "@stroke3\000Dashed\000"
            "@stroke4\000Double\000"
            "@stroke5\000Thin Thick Small Gap\000"
            "@stroke6\000Thin Thick Medium Gap\000"
            "@stroke7\000Thin Thick Large Gap\000"
            "@stroke8\000Thick Thin Small Gap\000"
            "@stroke9\000Thick Thin Medium Gap\000"
            "@stroke10\000Thick Thin Large Gap\000"
            "@stroke11\000Embossed\000"
            "@stroke12\000Engraved\000"
            "@stroke13\000Outset\000"
            "@stroke14\000Inset\000"
            "@stroke15\000Fine Dashed\000"
            "@stroke16\000Double Thin\000"
            "@stroke17\000Dash Dot\000"
            "@stroke18\000Dash Dot Dot\000";
        if(url==u".uno:SetBorderStyle") return // native/sdraw/SetBorderStyle
            "@tableClear\000No Borders\000"
            "@border1\000Outer Borders\000"
            "@border2\000All Borders\000"
            "@border4\000Left Border\000"
            "@border5\000Right Border\000"
            "@border6\000Top Border\000"
            "@border7\000Bottom Border\000"
            "@border10\000Top and Bottom\000"
            "@border11\000Left and Right\000";
        if(url==u".uno:FontworkAlignmentFloater") return // native/sdraw/FontworkAlignmentFloater
            "@align0\000Left\000"
            "@align1\000Center\000"
            "@align2\000Right\000"
            "@align4\000Stretch Justify\000";
        if(url==u".uno:FontworkCharacterSpacingFloater") return // native/sdraw/FontworkCharacterSpacingFloater
            "@space0\000Very Tight\000"
            "@space1\000Tight\000"
            "@space2\000Normal\000"
            "@space3\000Loose\000"
            "@space4\000Very Loose\000"
            "@space5\000Custom...\000"
            "@space6\000Enable Pair Kerning\000"
            "@space7\000Disable Pair Kerning\000";
        if(url==u".uno:ExtrusionDirectionFloater") return // native/sdraw/ExtrusionDirectionFloater
            "@direction0\000Top left\000"
            "@direction1\000Top\000"
            "@direction2\000Top right\000"
            "@direction3\000Left\000"
            "@direction4\000None\000"
            "@direction5\000Right\000"
            "@direction6\000Bottom left\000"
            "@direction7\000Bottom\000"
            "@direction8\000Bottom right\000"
            "@direction9\000Perspective\000"
            "@direction10\000Parallel\000";
        if(url==u".uno:ExtrusionLightingFloater") return // native/sdraw/ExtrusionLightingFloater
            "@lighting0\000Top left\000"
            "@lighting1\000Top\000"
            "@lighting2\000Top right\000"
            "@lighting3\000Left\000"
            "@lighting4\000Center\000"
            "@lighting5\000Right\000"
            "@lighting6\000Bottom left\000"
            "@lighting7\000Bottom\000"
            "@lighting8\000Bottom right\000"
            "@lighting9\000Bright\000"
            "@lighting10\000Normal\000"
            "@lighting11\000Dim\000";
        if(url==u".uno:ExtrusionSurfaceFloater") return // native/sdraw/ExtrusionSurfaceFloater
            "@surface0\000Wire Frame\000"
            "@surface1\000Matte\000"
            "@surface2\000Plastic\000"
            "@surface3\000Metal\000"
            "@surface4\000Metal (MS compatible)\000";
        if(url==u".uno:ExtrusionDepthFloater") return // native/sdraw/ExtrusionDepthFloater
            "@depth0\0000\000"
            "@depth1\00010 mm\000"
            "@depth2\00025 mm\000"
            "@depth3\00050 mm\000"
            "@depth4\000100 mm\000"
            "@depth5\0000.5 in\000"
            "@depth6\0001 in\000"
            "@depth7\0002 in\000"
            "@depth8\0004 in\000"
            "@depth9\000Infinity\000"
            "@depth10\000Custom...\000";
        if(url==u".uno:SaveAsMenu") return // native/sdraw/SaveAsMenu
            ".uno:SaveAs\000Save As...\000"
            ".uno:ExportTo\000Export...\000"
            ".uno:SaveACopy\000Save a Copy...\000"
            ".uno:SaveAsTemplate\000Save as Template...\000"
            "|.uno:SaveAsRemote\000Save Remote...\000";
        if(url==u".uno:Underline") return // native/sdraw/Underline
            "@underline0\000None\000"
            "@underline1\000Single\000"
            "@underline2\000Double\000"
            "@underline3\000Bold\000"
            "@underline4\000Dotted\000"
            "@underline5\000Bold Dotted\000"
            "@underline6\000Dash\000"
            "@underline7\000Long Dash\000"
            "@underline8\000Dash Dot\000"
            "@underline9\000Dash Dot Dot\000"
            "@underline10\000Wave\000"
            ".uno:FontEffectsDialog\000More Options...\000";
        if(url==u".uno:DefaultBullet") return // native/sdraw/DefaultBullet
            "@list1\000Preset 1\000"
            "@list2\000Preset 2\000"
            "@list3\000Preset 3\000"
            "@list4\000Preset 4\000"
            "@list5\000Preset 5\000"
            "@list6\000Preset 6\000"
            "@list7\000Preset 7\000"
            "@list8\000Preset 8\000"
            "@customList\000Customize...\000";
        if(url==u".uno:DefaultNumbering") return // native/sdraw/DefaultNumbering
            "@list1\000Preset 1\000"
            "@list2\000Preset 2\000"
            "@list3\000Preset 3\000"
            "@list4\000Preset 4\000"
            "@list5\000Preset 5\000"
            "@list6\000Preset 6\000"
            "@list7\000Preset 7\000"
            "@list8\000Preset 8\000"
            "@customList\000Customize...\000";
        if(url==u".uno:InsertTable") return // native/sdraw/InsertTable
            "@table2x2\0002 columns by 2 rows\000"
            "@table2x3\0002 columns by 3 rows\000"
            "@table3x2\0003 columns by 2 rows\000"
            "@table3x3\0003 columns by 3 rows\000"
            "@table4x3\0004 columns by 3 rows\000"
            "@table4x4\0004 columns by 4 rows\000"
            "@table5x5\0005 columns by 5 rows\000"
            ".uno:InsertTable\000Insert Table...\000";
    }
    return nullptr;
}
// End generated palette records

// Keep a frame and controller only for the duration of a click. A
// nested Xt loop or a dispatch can rebuild the panel or change its view.
struct ToolbarTarget251 {
    Menu* root;
    void *key=nullptr,*shell=nullptr;
    unsigned long parent=0;
    ToolbarSource251 source=nullptr;
    ToolbarFrame251 frame;
    css::uno::Reference<css::frame::XController> controller;

    explicit ToolbarTarget251(Menu* menu):root(menu) {
        for(const auto& p:panels) if(p.root==root) {
            key=p.key;shell=p.shell;source=p.source;parent=p.parent;
            break;
        }
        if(source) frame=source(key,nullptr);
        if(frame.is()) controller=frame->getController();
    }
    bool current(LineCatalog251* request=nullptr) const {
        if(!controller.is() || root->isDisposed()) return false;
        for(const auto& p:panels) if(p.key==key && p.shell==shell && p.root==root)
            return source(key,request)==frame && frame->getController()==controller;
        return false;
    }
    bool dispatch(const OUString& url,const css::uno::Sequence<css::beans::PropertyValue>& args) const {
        return current() && comphelper::dispatchCommand(url,frame,args);
    }
};

// Use the same property types as the stock toolbar controllers. Keep the
// menu tokens private so malformed records never become dispatch URLs.
static bool preset251(const ToolbarTarget251& target,const OUString& url,const OUString& token) {
    using namespace css;
    auto send=[&](const OUString& cmd,const OUString& key,const auto& value) {
        uno::Sequence<beans::PropertyValue> args(1);
        auto* arg=args.getArray();
        arg->Name=key;
        arg->Value<<=value;
        return target.dispatch(cmd,args);
    };
    auto index=[&](const OUString& prefix,int limit) {
        if(!token.startsWith(prefix)) return -1;
        auto suffix=token.copy(prefix.getLength());
        int i=suffix.toInt32();
        return i>=0 && i<limit && suffix==OUString::number(i) ? i : -1;
    };
    if(url==u".uno:FontworkAlignmentFloater") {
        int i=index(u"@align"_ustr,5);
        return i>=0 && i!=3 && send(u".uno:FontworkAlignment"_ustr,u"FontworkAlignment"_ustr,sal_Int32(i));
    }
    if(url==u".uno:FontworkCharacterSpacingFloater") {
        int i=index(u"@space"_ustr,8);
        if(i<0) return false;
        if(i>=6) return send(u".uno:FontworkKernCharacterPairs"_ustr,u"FontworkKernCharacterPairs"_ustr,i==6);
        if(i==5) {
            LineCatalog251 query{};
            query.kind=LineCatalog251::Kind::Spacing;
            sal_Int32 spacing=0;
            return target.current(&query) && (query.value>>=spacing) &&
                   send(u".uno:FontworkCharacterSpacingDialog"_ustr,u"FontworkCharacterSpacing"_ustr,spacing);
        }
        constexpr sal_Int32 step[]={80,90,100,120,150};
        return send(u".uno:FontworkCharacterSpacing"_ustr,u"FontworkCharacterSpacing"_ustr,step[i]);
    }
    if(url==u".uno:ExtrusionDirectionFloater") {
        int i=index(u"@direction"_ustr,11);
        if(i<0) return false;
        if(i>=9) return send(u".uno:ExtrusionProjection"_ustr,u"ExtrusionProjection"_ustr,sal_Int32(i-9));
        constexpr sal_Int32 skew[]={135,90,45,180,0,-360,-135,-90,-45};
        return send(u".uno:ExtrusionDirection"_ustr,u"ExtrusionDirection"_ustr,skew[i]);
    }
    if(url==u".uno:ExtrusionLightingFloater") {
        int i=index(u"@lighting"_ustr,12);
        if(i>=9) return send(u".uno:ExtrusionLightingIntensity"_ustr,u"ExtrusionLightingIntensity"_ustr,sal_Int32(i-9));
        return i>=0 && send(u".uno:ExtrusionLightingDirection"_ustr,u"ExtrusionLightingDirection"_ustr,sal_Int32(i));
    }
    if(url==u".uno:ExtrusionSurfaceFloater") {
        int i=index(u"@surface"_ustr,5);
        return i>=0 && send(u".uno:ExtrusionSurface"_ustr,u"ExtrusionSurface"_ustr,sal_Int32(i));
    }
    if(url==u".uno:ExtrusionDepthFloater") {
        int i=index(u"@depth"_ustr,11);
        if(i<0) return false;
        if(i==10) {
            LineCatalog251 query{};
            query.kind=LineCatalog251::Kind::Depth;
            if(!target.current(&query)) return false;
            uno::Sequence<beans::PropertyValue> args(2);
            auto* p=args.getArray();
            p[0].Name=u"Depth"_ustr;p[0].Value=query.value;
            p[1].Name=u"Metric"_ustr;p[1].Value=query.cap;
            return target.dispatch(u".uno:ExtrusionDepthDialog"_ustr,args);
        }
        constexpr double depth[]={0,1000,2500,5000,10000,1270,2540,5080,10160,338666.6};
        return send(u".uno:ExtrusionDepth"_ustr,u"ExtrusionDepth"_ustr,depth[i]);
    }
    if(url==u".uno:Underline") {
        constexpr FontLineStyle styles[]={LINESTYLE_NONE,LINESTYLE_SINGLE,LINESTYLE_DOUBLE,
            LINESTYLE_BOLD,LINESTYLE_DOTTED,LINESTYLE_BOLDDOTTED,LINESTYLE_DASH,
            LINESTYLE_LONGDASH,LINESTYLE_DASHDOT,LINESTYLE_DASHDOTDOT,LINESTYLE_WAVE};
        int i=index(u"@underline"_ustr,std::size(styles));
        LineCatalog251 current{};
        current.kind=LineCatalog251::Kind::Underline;
        if(i<0 || !target.current(&current)) return false;
        uno::Sequence<beans::PropertyValue> args(3);
        auto* p=args.getArray();
        p[0].Name=u"Underline.LineStyle"_ustr;p[0].Value<<=sal_Int32(styles[i]);
        p[1].Name=u"Underline.HasColor"_ustr;p[1].Value=current.cap;
        p[2].Name=u"Underline.Color"_ustr;p[2].Value=current.value;
        return target.dispatch(url,args);
    }
    if(url==u".uno:DefaultBullet" || url==u".uno:DefaultNumbering") {
        if(token==u"@customList") return send(u".uno:OutlineBullet"_ustr,u"Page"_ustr,u"customize"_ustr);
        int i=index(u"@list"_ustr,9);
        if(i<1) return false;
        return url==u".uno:DefaultBullet"?
            send(u".uno:SetBullet"_ustr,u"BulletIndex"_ustr,sal_uInt16(i)):
            send(u".uno:SetNumber"_ustr,u"SetNumber"_ustr,sal_uInt16(i));
    }
    if(url==u".uno:InsertSection" || url==u".uno:InsertFrameInteract") {
        int count=index(u"@columns"_ustr,7);
        if(count<=0) return false;
        if(url==u".uno:InsertSection") return send(url,u"Columns"_ustr,sal_Int16(count));
        uno::Sequence<beans::PropertyValue> args(2);
        auto* p=args.getArray();
        p[0].Name=u"Columns"_ustr;p[0].Value<<=sal_Int16(count);
        p[1].Name=u"Modifier"_ustr;p[1].Value<<=sal_Int16(0);
        return target.dispatch(url,args);
    }
    if(url==u".uno:InsertTable" || url==u".uno:ShowMultiplePages") {
        if(!token.startsWith(u"@table") || token.getLength()!=9 || token[7]!='x' ||
           token[6]<'1' || token[6]>'9' || token[8]<'1' || token[8]>'9') return false;
        uno::Sequence<beans::PropertyValue> args(2);
        auto* p=args.getArray();
        p[0].Name=u"Columns"_ustr;p[0].Value<<=sal_Int16(token[6]-'0');
        p[1].Name=u"Rows"_ustr;p[1].Value<<=sal_Int16(token[8]-'0');
        return target.dispatch(url,args);
    }
    if(url==u".uno:XLineStyle") {
        const drawing::LineStyle styles[]={drawing::LineStyle_NONE,drawing::LineStyle_SOLID,
                                           drawing::LineStyle_DASH};
        int i=index(u"@line"_ustr,3);
        return i>=0 && send(url,u"XLineStyle"_ustr,styles[i]);
    }
    if(url==u".uno:FillStyle") {
        const drawing::FillStyle styles[]={drawing::FillStyle_NONE,drawing::FillStyle_SOLID,
            drawing::FillStyle_GRADIENT,drawing::FillStyle_HATCH,drawing::FillStyle_BITMAP};
        int i=index(u"@fill"_ustr,5);
        return i>=0 && send(url,u"FillStyle"_ustr,styles[i]);
    }
    if(url==u".uno:LineEndStyle") {
        if(token!=u"@removeStart" && token!=u"@removeEnd") return false;
        return send(url,token==u"@removeStart"?u"LineStart"_ustr:u"LineEnd"_ustr,
                    drawing::PolyPolygonBezierCoords());
    }
    // Calc consumes twips for these slots. Thin is 0.75 pt and diagonal
    // hairlines are 0.05 pt. An empty line has NONE, not style zero.
    auto line=[](sal_Int16 style,sal_Int16 width) {
        return table::BorderLine2(0,0,width,0,style,width);
    };
    const auto empty=line(table::BorderLineStyle::NONE,0);
    if(url==u".uno:LineStyle") {
        int i=index(u"@stroke"_ustr,19);
        return i>=0 && send(url,u"LineStyle"_ustr, i==0 ? empty : line(sal_Int16(i-1),15));
    }
    if(url!=u".uno:SetBorderStyle") return false;
    const bool clearTable=token==u"@tableClear";
    int i=clearTable?0:index(u"@border"_ustr,12);
    if(i<0) return false;
    // As in DispatchBorders in svx/source/tbxctrls/tbcontrl.cxx, clear
    // both independent diagonals on None. Do not touch them for a side.
    if(!clearTable && (i==0 || i==3 || i==8 || i==9)) {
        auto diagonal=i==0?empty:line(table::BorderLineStyle::SOLID,1);
        if(i!=9 && !send(u".uno:BorderTLBR"_ustr,u"BorderTLBR"_ustr,diagonal)) return false;
        if(i!=8 && !send(u".uno:BorderBLTR"_ustr,u"BorderBLTR"_ustr,diagonal)) return false;
        if(i!=0) return true;
    }
    // SvxBoxInfoItemValidFlags, in the order used by the Calc popup.
    constexpr int top=1,bottom=2,left=4,right=8,horizontal=16,vertical=32,distance=64;
    constexpr int masks[]={63,15,63,0,left,right,top,bottom,0,0,top|bottom,left|right};
    int valid=masks[i];
    auto edge=[&](int side) {
        return uno::Any(i && (valid&side) ? line(table::BorderLineStyle::SOLID,15) : empty);
    };
    // SvxBoxItem and SvxBoxInfoItem QueryValue use ordered heterogeneous
    // sequences. The validity mask leaves unrequested edges unchanged.
    uno::Any zero(sal_Int32(0));
    uno::Sequence<uno::Any> outer{edge(left),edge(right),edge(bottom),edge(top),
                                   zero,zero,zero,zero,zero};
    uno::Sequence<uno::Any> inner{edge(horizontal),edge(vertical),uno::Any(sal_Int16(0)),
                                   uno::Any(sal_Int16(valid|distance)),zero};
    uno::Sequence<beans::PropertyValue> args(2);
    auto* values=args.getArray();
    values[0].Name=u"OuterBorder"_ustr;values[0].Value<<=outer;
    values[1].Name=u"InnerBorder"_ustr;values[1].Value<<=inner;
    return target.dispatch(url,args);
}

// A row chooses the entire prefix ending at that action. Retain order and
// duplicate labels. No document strings survive the synchronous dialog.
struct HistoryChoice251 {
    item251 rows[4]{};
    static int changed(void* data,int row,const char*,int index) {
        if(row!=1) return 0;
        auto& self=*static_cast<HistoryChoice251*>(data);
        self.rows[1].checked=index;
        self.rows[2].enabled=index>=0 && index<self.rows[1].length;
        return 1;
    }
    bool run(const ToolbarTarget251& target,bool undo) {
        LineCatalog251 opened{};
        opened.kind=undo?LineCatalog251::Kind::Undo:LineCatalog251::Kind::Redo;
        if(!target.current(&opened) || opened.names.empty() || opened.names.size()>32767) return false;
        layout251 layout[4]{};
        for(auto& row:layout) row.parent=-1;
        std::vector<char> labels;
        for(size_t i=0;i<opened.names.size();++i) {
            auto text=menuText251(OUString::number(sal_Int32(i+1))+u". "_ustr+opened.names[i]);
            if(text.indexOf('\0')>=0) return false;
            labels.insert(labels.end(),text.getStr(),text.getStr()+text.getLength()+1);
        }
        rows[0]={LABEL251,1,0,0,undo?"Undo through this action":"Redo through this action",0};
        rows[1]={LIST251,1,0,int(opened.names.size()),labels.data(),0};
        rows[2]={ACTION251,1,0,0,undo?"Undo":"Redo",0};
        rows[3]={ACTION251,1,0,0,"Cancel",0};
        widgetops251 action{};
        action.canFocus=action.width=action.height=-1;
        action.background=DEFAULT_BG251;
        layout[2].ops=&action;
        int result=sst251_form_v33(target.parent,undo?"Undo Actions":"Redo Actions",
                                  rows,2,4,2,3,changed,this,layout);
        if(result==3) return true;
        if(result!=2 || !rows[2].enabled || rows[1].checked<0 || rows[1].checked>=rows[1].length)
            return false;
        // The modal loop may have delivered edits or switched the frame.
        LineCatalog251 now{};
        now.kind=opened.kind;
        if(!target.current(&now) || now.names!=opened.names) return false;
        css::uno::Sequence<css::beans::PropertyValue> args(1);
        auto& count=args.getArray()[0];
        count.Name=undo?u"Undo"_ustr:u"Redo"_ustr;
        count.Value<<=sal_Int16(rows[1].checked+1);
        return target.dispatch(undo?u".uno:Undo"_ustr:u".uno:Redo"_ustr,args);
    }
};

struct ToolbarChoice251 {
    item251 rows[5]{};
    const std::vector<OUString>* options=nullptr;
    OString entry;
    int apply=2;
    enum class Kind { Name, Points, Millimeters, RGB };
    Kind kind=Kind::Name;
    int number=-1;
    // Common document colors from standard.soc. Accept any RGB value,
    // independently of the screen depth and the CDE interface palette.
    static int rgb(const char* p) {
        if(*p=='#') ++p;
        int value=0;
        for(int i=0;i<6;++i) {
            char c=*p++;
            if(c>='0' && c<='9') value=value*16+c-'0';
            else if(c>='A' && c<='F') value=value*16+c-'A'+10;
            else if(c>='a' && c<='f') value=value*16+c-'a'+10;
            else return -1;
        }
        return *p ? -1 : value;
    }

    // FontSizeBox stores tenths of a point. Draw's metricfieldbox
    // stores hundredths of a millimeter and permits a zero hairline.
    static int metric(const char* p,bool width) {
        if(!p || *p<'0' || *p>'9') return -1;
        int value=0;
        while(*p>='0' && *p<='9') {
            value=value*10+(*p++-'0');
            if(value>999) return -1;
        }
        bool decimal=*p=='.' || *p==',';
        if(decimal) {
            ++p;
            if(*p<'0' || *p>'9') return -1;
        }
        for(int digits=width?2:1;digits;--digits) {
            value*=10;
            if(decimal && *p>='0' && *p<='9') value+=*p++-'0';
        }
        if(*p || (width ? value>5000 : value<20)) return -1;
        return value;
    }

    static int changed(void* data,int index,const char* text,int state) {
        auto& self=*static_cast<ToolbarChoice251*>(data);
        auto& button=self.rows[self.apply];
        if(index==1) {
            if(state==ENTRY_ACTIVATE251) return button.enabled ? ENTRY_DEFAULT251 : 1;
            if(!text) return 0;
            self.entry=OString(text);
            if(self.kind==Kind::RGB) {
                self.number=rgb(text);
                button.enabled=self.number>=0;
                self.rows[2].checked=-1;
            } else if(!self.options) {
                self.number=metric(text,self.kind==Kind::Millimeters);
                button.enabled=self.number>=0;
            } else {
                const auto& names=*self.options;
                const OUString value=OStringToOUString(self.entry,osl_getThreadTextEncoding());
                auto found=std::lower_bound(names.begin(),names.end(),value);
                button.enabled=found!=names.end() && *found==value;
                self.rows[2].checked=button.enabled?static_cast<int>(found-names.begin()):-1;
            }
        } else if(index==2 && self.options && state>=0 && state<self.rows[2].length) {
            self.rows[2].checked=state;
            self.entry=menuText251((*self.options)[state]);
            if(self.kind==Kind::RGB) {
                self.entry=OString(self.entry.getStr(),7);
                self.number=rgb(self.entry.getStr());
                button.enabled=self.number>=0;
            } else button.enabled=1;
        } else return 0;
        self.rows[1].text=self.entry.getStr();
        return 1;
    }

    int run(unsigned long parent,const char* title,const std::vector<OUString>& names) {
        std::vector<char> packed;
        layout251 layout[5]{};
        for(auto& row:layout) row.parent=-1;
        const bool numeric=kind==Kind::Points || kind==Kind::Millimeters;
        rows[1]={FIELD251,1,0,numeric?5:0,"",0};
        if(!numeric) {
            apply=3;
            options=&names;
            if(names.empty() || names.size()>32767) return -1;
            for(const auto& name:names) {
                OString bytes=menuText251(name);
                if(bytes.isEmpty() || bytes.indexOf('\0')>=0) return -1;
                packed.insert(packed.end(),bytes.getStr(),bytes.getStr()+bytes.getLength()+1);
            }
            rows[2]={LIST251,1,-1,static_cast<int>(names.size()),packed.data(),0};
        }
        const char* prompt=title;
        if(kind==Kind::Points) prompt="Size in points (2 - 999.9)";
        if(kind==Kind::Millimeters) prompt="Width in mm (0 - 50.00)";
        if(kind==Kind::RGB) prompt="Document color (#RRGGBB)";
        rows[0]={LABEL251,1,0,0,prompt,0};
        // Give the insensitive action the same caption binding as Weld
        // buttons. The synchronous form retires it before this scope ends.
        widgetops251 action{};
        action.canFocus=action.width=action.height=-1;
        action.background=DEFAULT_BG251;
        layout[apply].ops=&action;
        rows[apply]={ACTION251,0,0,0,"Apply",0};
        rows[apply+1]={ACTION251,1,0,0,"Cancel",0};
        return sst251_form_v33(parent,title,rows,apply,apply+2,apply,apply+1,changed,this,layout);
    }
};

static const char* documentColor251(const OUString& command) {
    if(command==u".uno:Color" || command==u".uno:FontColor") return "Text Color";
    if(command==u".uno:CharBackColor") return "Highlight Color";
    if(command==u".uno:BackgroundColor") return "Background Color";
    if(command==u".uno:TableCellBackgroundColor") return "Table Cell Background Color";
    if(command==u".uno:Extrusion3DColor") return "Extrusion Color";
    if(command==u".uno:FrameLineColor") return "Border Color";
    if(command==u".uno:XLineColor") return "Line Color";
    if(command==u".uno:FillColor") return "Fill Color";
    return nullptr;
}

static void appendCodePoint251(OUStringBuffer& label,sal_uInt32 code) {
    // Keep at least four digits, including for zero. Supplementary
    // characters need five or six digits even on an 8-bit desktop.
    label.append(u"U+"_ustr);
    for(int shift=code>0xfffff?20:code>0xffff?16:12;shift>=0;shift-=4)
        label.append(u"0123456789ABCDEF"[(code>>shift)&15]);
}

static bool symbolChoice251(const ToolbarTarget251& target,void* anchor) {
    LineCatalog251 query{};
    query.kind=LineCatalog251::Kind::Characters;
    sal_Int32 recent=0;
    if(!target.current(&query) || !(query.value>>=recent) || recent<0 ||
       query.names.size()%2 || size_t(recent)>query.names.size()/2) return false;
    std::vector<char> packed;
    auto append=[&](const OString& value) {
        packed.insert(packed.end(),value.getStr(),value.getStr()+value.getLength()+1);
    };
    for(size_t i=0;i<query.names.size();i+=2) {
        const auto& symbol=query.names[i];
        const auto& font=query.names[i+1];
        if(symbol.isEmpty() || font.indexOf('\0')>=0) return false;
        bool favorite=i/2>=size_t(recent);
        if(i && i/2==size_t(recent)) packed.push_back('|');
        append(OString::number(sal_Int32(i/2)));
        OUStringBuffer label;
        label.append(favorite?u"Favorite: "_ustr:u"Recent: "_ustr);
        auto bytes=OUStringToOString(symbol,osl_getThreadTextEncoding());
        if(symbol[0]>=32 && symbol.indexOf('\0')<0 &&
           OStringToOUString(bytes,osl_getThreadTextEncoding())==symbol)
            label.append(symbol).append(u"  "_ustr);
        for(sal_Int32 j=0;j<symbol.getLength();) {
            appendCodePoint251(label,symbol.iterateCodePoints(&j));
            label.append(u' ');
        }
        label.append(font);
        append(menuText251(label.makeStringAndClear()));
    }
    if(!packed.empty()) packed.push_back('|');
    append("more"_ostr);
    append("More Characters..."_ostr);
    packed.push_back(0);
    const char* selected=nullptr;
    if(native_palette251(anchor,packed.data(),&selected)<0) return false;
    if(!selected) return true;
    if(!std::strcmp(selected,"more"))
        return target.dispatch(u".uno:InsertSymbol"_ustr,{});
    OString key(selected);
    sal_Int32 index=key.toInt32();
    if(index<0 || key!=OString::number(index) || size_t(index)>=query.names.size()/2) return false;
    css::uno::Sequence<css::beans::PropertyValue> args(2);
    auto* p=args.getArray();
    p[0].Name=u"Symbols"_ustr;p[0].Value<<=query.names[2*index];
    p[1].Name=u"FontName"_ustr;p[1].Value<<=query.names[2*index+1];
    return target.dispatch(u".uno:InsertSymbol"_ustr,args);
}

static bool documentBullets251(const ToolbarTarget251& target,
                               const css::uno::Sequence<OUString>& symbols) {
    // The first UTF-16 unit is the symbol and the remainder the font, as
    // supplied by Writer. A locale conversion must never change either.
    std::vector<std::pair<OUString,sal_Int32>> order;
    for(sal_Int32 i=0;i<symbols.getLength();++i) {
        auto& item=symbols[i];
        if(item.isEmpty()) return false;
        OUStringBuffer title;
        appendCodePoint251(title,item[0]);
        title.append(u"  "_ustr).append(item.subView(1));
        order.emplace_back(title.makeStringAndClear(),i);
    }
    std::sort(order.begin(),order.end());
    std::vector<OUString> names;
    for(auto& item:order) names.push_back(item.first);
    ToolbarChoice251 choice;
    int result=choice.run(target.parent,"Document Bullets",names);
    if(result==choice.apply+1) return true;
    int index=choice.rows[2].checked;
    if(result!=choice.apply || !choice.rows[choice.apply].enabled ||
       index<0 || size_t(index)>=order.size()) return false;
    const auto& item=symbols[order[index].second];
    LineCatalog251 query{};
    query.kind=LineCatalog251::Kind::Bullets;
    css::uno::Sequence<OUString> active;
    if(!target.current(&query) || !(query.value>>=active) ||
       std::find(active.begin(),active.end(),item)==active.end()) return false;
    css::uno::Sequence<css::beans::PropertyValue> args(2);
    auto* p=args.getArray();
    p[0].Name=u"BulletChar"_ustr;p[0].Value<<=item.copy(0,1);
    p[1].Name=u"BulletFont"_ustr;p[1].Value<<=item.copy(1);
    return target.dispatch(u".uno:SetBullet"_ustr,args);
}

static bool lineChoice251(const ToolbarTarget251& target,const OUString& token) {
    using namespace css;
    using Kind=LineCatalog251::Kind;
    LineCatalog251 query{};
    const char* title;
    if(token==u"@dashList") {query.kind=Kind::Dash;title="Dash Pattern";}
    else if(token==u"@startList") {query.kind=Kind::Start;title="Start Marker";}
    else if(token==u"@endList") {query.kind=Kind::End;title="End Marker";}
    else return false;
    if(!target.current(&query)) return false;
    auto& names=query.names;
    std::sort(names.begin(),names.end());
    ToolbarChoice251 choice;
    int result=choice.run(target.parent,title,names);
    if(result==choice.apply+1) return true;
    if(result!=choice.apply || !choice.rows[choice.apply].enabled) return false;
    int index=choice.rows[2].checked;
    if(index<0 || size_t(index)>=names.size()) return false;
    query.selected=names[index];
    if(!target.current(&query)) return false;
    uno::Sequence<beans::PropertyValue> args(1);
    auto& prop=args.getArray()[0];
    prop.Value=query.value;
    if(query.kind!=Kind::Dash) {
        prop.Name=query.kind==Kind::Start?u"LineStart"_ustr:u"LineEnd"_ustr;
        return target.dispatch(u".uno:LineEndStyle"_ustr,args);
    }
    // Preserve SvxLineBox's ordering. The dash determines its cap and
    // both must be set before the actual line style changes.
    prop.Name=u"LineDash"_ustr;
    if(!target.dispatch(u".uno:LineDash"_ustr,args)) return false;
    args.getArray()[0].Name=u"LineCap"_ustr;
    args.getArray()[0].Value=query.cap;
    if(!target.dispatch(u".uno:LineCap"_ustr,args)) return false;
    return preset251(target,u".uno:XLineStyle"_ustr,u"@line2"_ustr);
}

static bool toolbarChoice251(const ToolbarTarget251& target,const OUString& command,const char* colorTitle) {
    using namespace css;
    auto parent=target.parent;
    const auto& frame=target.frame;
    const auto& controller=target.controller;
    if(!target.current()) return false;
    const bool size=command==u".uno:FontHeight";
    const bool classification=command==u".uno:ClassificationApply";
    const bool style=command==u".uno:StyleApply";
    const bool width=command==u".uno:LineWidth";
    std::vector<OUString> names;
    ToolbarChoice251 choice;
    const char* title="Font Name";
    OUString openedPolicy;
    if(classification) {
        LineCatalog251 query{};
        query.kind=LineCatalog251::Kind::Classification;
        if(!target.current(&query) || !(query.value>>=openedPolicy)) return false;
        names=std::move(query.names);
        title="Classification";
    } else if(colorTitle) {
        choice.kind=ToolbarChoice251::Kind::RGB;
        title=colorTitle;
        names={u"#000000 Black"_ustr,u"#808080 Gray"_ustr,u"#FFFFFF White"_ustr,
               u"#FFFF00 Yellow"_ustr,u"#FF8000 Orange"_ustr,u"#FF0000 Red"_ustr,
               u"#BF0041 Magenta"_ustr,u"#800080 Purple"_ustr,u"#2A6099 Blue"_ustr,
               u"#158466 Teal"_ustr,u"#00A933 Green"_ustr};
    } else if(width || size) {
        choice.kind=width?ToolbarChoice251::Kind::Millimeters:ToolbarChoice251::Kind::Points;
        title=width?"Line Width":"Font Size";
    } else if(style) {
        title="Paragraph Style";
        uno::Reference<css::style::XStyleFamiliesSupplier> supplier(controller->getModel(),uno::UNO_QUERY_THROW);
        uno::Reference<container::XNameAccess> group;
        if(!(supplier->getStyleFamilies()->getByName(u"ParagraphStyles"_ustr)>>=group) || !group.is())
            return false;
        // The style slot expects the document's UI name, not the API key.
        for(const auto& key:group->getElementNames()) {
            uno::Reference<beans::XPropertySet> entry;
            OUString label;
            if(!(group->getByName(key)>>=entry) || !entry.is() ||
               !(entry->getPropertyValue(u"DisplayName"_ustr)>>=label)) return false;
            names.push_back(label);
        }
    } else {
        uno::Reference<awt::XWindowPeer> peer(frame->getContainerWindow(),uno::UNO_QUERY_THROW);
        auto toolkit=peer->getToolkit();
        if(!toolkit.is()) return false;
        auto device=toolkit->createScreenCompatibleDevice(1,1);
        if(!device.is()) return false;
        for(const auto& font:device->getFontDescriptors())
            if(!font.Name.isEmpty()) names.push_back(font.Name);
    }
    if(choice.kind==ToolbarChoice251::Kind::Name) {
        std::sort(names.begin(),names.end());
        names.erase(std::unique(names.begin(),names.end()),names.end());
    }
    int result=choice.run(parent,title,names);
    if(result==choice.apply+1) return true;
    if(result!=choice.apply || !choice.rows[choice.apply].enabled || !target.current()) return false;
    if(classification) {
        // A policy change or manual classification while the dialog was
        // open invalidates the choice, even if the label is still present.
        int index=choice.rows[2].checked;
        if(index<0 || size_t(index)>=names.size()) return false;
        LineCatalog251 query{};
        query.kind=LineCatalog251::Kind::Classification;
        query.selected=names[index];
        OUString active;
        if(!target.current(&query) || !(query.value>>=active) || active!=openedPolicy) return false;
        uno::Sequence<beans::PropertyValue> fields(2);
        auto* args=fields.getArray();
        args[0].Name=u"Name"_ustr;
        args[0].Value<<=query.selected;
        args[1].Name=u"Type"_ustr;
        args[1].Value<<=active;
        return target.dispatch(command,fields);
    }
    uno::Sequence<beans::PropertyValue> args(style?2:1);
    auto* values=args.getArray();
    if(width || colorTitle) {
        values[0].Name=width?u"LineWidth"_ustr:OUString(command.copy(5)+u".Color");
        values[0].Value<<=static_cast<sal_Int32>(choice.number);
    } else if(size) {
        values[0].Name=u"FontHeight.Height"_ustr;
        values[0].Value<<=(choice.number/10.0f);
    } else {
        values[0].Name=style?u"Template"_ustr:u"CharFontName.FamilyName"_ustr;
        values[0].Value<<=names[choice.rows[2].checked];
        if(style) {
            values[1].Name=u"Family"_ustr;
            values[1].Value<<=static_cast<sal_Int16>(SfxStyleFamily::Para);
        }
    }
    return target.dispatch(command,args);
}
}
