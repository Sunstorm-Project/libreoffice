# SPDX-License-Identifier: MPL-2.0
"""Refresh visible break lines at the existing idle checkpoint in Calc."""
from hashlib import sha256

stem = 'sc/source/ui/view/gridwin4'
control = 'f022af680b249f8b785d377202eb19adc7dadc9bd56b49bf77db467db833c48d'
source = '9f17a0ae65eca1e56eeea73734716048e32600cf9d81b700ac2d1b8f26a7b092'

helper = """
namespace {
template<typename Index> struct BreakEdge251
{
    Index cell;
    ScBreakType before;
    bool collapsed;
};

// DrawGrid paints the line after each visible cell. A break anywhere
// within a hidden run can affect that one line. Treat it as dirty without
// scanning every hidden row or allocating a copy of every sheet break.
template<typename Index, typename Hidden, typename Break>
void rememberEdges251(std::vector<BreakEdge251<Index>>& edges, Index first, Index last,
                      Index limit, Hidden hidden, Break getBreak)
{
    for (Index cell = first; cell <= last && cell < limit; ++cell)
    {
        Index end = cell;
        if (hidden(cell, &end))
        {
            cell = end;
            continue;
        }
        const bool collapsed = hidden(cell + 1, &end);
        edges.push_back({cell, collapsed ? ScBreakType::NONE : getBreak(cell + 1), collapsed});
        if (collapsed)
            cell = end;
    }
}

template<typename Index, typename Break, typename Add>
void changedEdges251(const std::vector<BreakEdge251<Index>>& edges, Break getBreak, Add add)
{
    for (const auto& edge : edges)
        if (edge.collapsed || edge.before != getBreak(edge.cell + 1))
            add(edge.cell);
}
}

"""

before = """
            // The timer belongs to one pane, but page breaks belong to the
            // whole sheet. Include every open view and both sides of splits.
            std::vector<BreakEdge251<SCCOL>> columns;
            std::vector<BreakEdge251<SCROW>> rows;
            auto colBreak = [&](SCCOL col) { return rDoc.HasColBreak(col, nCurrentTab); };
            auto rowBreak = [&](SCROW row) { return rDoc.HasRowBreak(row, nCurrentTab); };
            auto visitPanes = [&](auto visit) {
                for (auto* shell = SfxViewShell::GetFirst(); shell; shell = SfxViewShell::GetNext(*shell))
                {
                    auto* view = dynamic_cast<ScTabViewShell*>(shell);
                    if (!view)
                        continue;
                    auto& data = view->GetViewData();
                    if (&data.GetDocument() != &rDoc || data.CurrentTabForData() != nCurrentTab
                        || !data.GetOptions().GetOption(sc::ViewOption::PAGEBREAKS))
                        continue;
                    bool seenX[2]{}, seenY[2]{};
                    for (int i = 0; i < 4; ++i)
                    {
                        auto pos = static_cast<ScSplitPos>(i);
                        auto* pane = data.GetView()->GetWindowByPos(pos);
                        if (pane && pane->IsVisible())
                            visit(data, pos, pane, seenX[WhichH(pos)], seenY[WhichV(pos)]);
                    }
                }
            };
            visitPanes([&](auto& data, auto pos, auto*, bool& seenColumn, bool& seenRow) {
                auto x = WhichH(pos);
                auto y = WhichV(pos);
                if (!seenColumn)
                {
                    seenColumn = true;
                    SCCOL first = data.GetPosX(x);
                    SCCOL last = first + data.VisibleCellsX(x) + 1;
                    rememberEdges251(columns, first, last, rDoc.MaxCol(),
                        [&](SCCOL col, SCCOL* end) { return rDoc.ColHidden(col, nCurrentTab, nullptr, end); },
                        colBreak);
                }
                if (!seenRow)
                {
                    seenRow = true;
                    SCROW first = data.GetPosY(y);
                    SCROW last = first + data.VisibleCellsY(y) + 1;
                    rememberEdges251(rows, first, last, rDoc.MaxRow(),
                        [&](SCROW row, SCROW* end) { return rDoc.RowHidden(row, nCurrentTab, nullptr, end); },
                        rowBreak);
                }
            });
"""

after = """            // ScDocShell::PostPaint combines disjoint ranges into one
            // bounding box. Keep these display-only lines separate and clip
            // to each pane. DrawGrid uses the last pixel before the next
            // cell, mirrored horizontally on a right-to-left sheet.
            std::vector<SCCOL> changedColumns;
            std::vector<SCROW> changedRows;
            changedEdges251(columns, colBreak, [&](SCCOL col) {
                changedColumns.push_back(col);
            });
            changedEdges251(rows, rowBreak, [&](SCROW row) {
                changedRows.push_back(row);
            });
            if (!changedColumns.empty() || !changedRows.empty())
            {
                const int sign = rDoc.IsLayoutRTL(nCurrentTab) ? -1 : 1;
                visitPanes([&](auto& data, auto pos, auto* pane, bool&, bool&) {
                    const auto size = pane->GetOutputSizePixel();
                    if (size.Width() <= 0 || size.Height() <= 0)
                        return;
                    const SCCOL left = data.GetPosX(WhichH(pos));
                    const SCROW top = data.GetPosY(WhichV(pos));
                    for (auto col : changedColumns)
                    {
                        if (col < left)
                            continue;
                        const auto x = data.GetScrPos(col + 1, top, pos).X() - sign;
                        if (x >= 0 && x < size.Width())
                        {
                            // Include the crossing strokes. A one-pixel clip loses
                            // horizontal grid lines at dashed break intersections.
                            const auto first = x > 0 ? x - 1 : x;
                            const auto last = x + 1 < size.Width() ? x + 1 : x;
                            pane->Invalidate(pane->PixelToLogic(tools::Rectangle(first, 0, last, size.Height()-1)));
                        }
                    }
                    for (auto row : changedRows)
                    {
                        if (row < top)
                            continue;
                        const auto y = data.GetScrPos(left, row + 1, pos).Y() - 1;
                        if (y >= 0 && y < size.Height())
                        {
                            const auto first = y > 0 ? y - 1 : y;
                            const auto last = y + 1 < size.Height() ? y + 1 : y;
                            pane->Invalidate(pane->PixelToLogic(tools::Rectangle(0, first, size.Width()-1, last)));
                        }
                    }
                });
            }"""


def transform(text):
    if sha256(text.encode()).hexdigest()!=source:
        raise ValueError('review Calc first-paint timer and break semantics')
    marker = 'IMPL_LINK(ScGridWindow, InitiatePageBreaksTimer, Timer*, pTimer, void)'
    first = text.index(marker)
    start = text.index('            // Even setting the same size', first)
    post = text.index('            pDocSh->PostPaint(0, 0, nCurrentTab,', start)
    end = text.index('\n',post)
    return (text[:first] + helper + text[first:start] + before
            + text[start:post] + after + text[end:])
