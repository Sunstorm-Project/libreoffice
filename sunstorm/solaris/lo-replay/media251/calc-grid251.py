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
                    if (!pane || !pane->IsVisible())
                        continue;
                    auto x = WhichH(pos);
                    auto y = WhichV(pos);
                    if (!seenX[x])
                    {
                        seenX[x] = true;
                        SCCOL first = data.GetPosX(x);
                        SCCOL last = first + data.VisibleCellsX(x) + 1;
                        rememberEdges251(columns, first, last, rDoc.MaxCol(),
                            [&](SCCOL col, SCCOL* end) { return rDoc.ColHidden(col, nCurrentTab, nullptr, end); },
                            colBreak);
                    }
                    if (!seenY[y])
                    {
                        seenY[y] = true;
                        SCROW first = data.GetPosY(y);
                        SCROW last = first + data.VisibleCellsY(y) + 1;
                        rememberEdges251(rows, first, last, rDoc.MaxRow(),
                            [&](SCROW row, SCROW* end) { return rDoc.RowHidden(row, nCurrentTab, nullptr, end); },
                            rowBreak);
                    }
                }
            }
"""

after = """            ScRangeList damage;
            changedEdges251(columns, colBreak, [&](SCCOL col) {
                damage.push_back(ScRange(col, 0, nCurrentTab, col, rDoc.MaxRow(), nCurrentTab));
            });
            changedEdges251(rows, rowBreak, [&](SCROW row) {
                damage.push_back(ScRange(0, row, nCurrentTab, rDoc.MaxCol(), row, nCurrentTab));
            });
            // A zero width hint keeps PaintArea from extending a grid-only
            // update to the right edge. Text and formatting have not changed.
            if (!damage.empty())
                pDocSh->PostPaint(damage, PaintPartFlags::Grid, 0, 0);"""


def transform(text):
    if sha256(text.encode()).hexdigest()!=source:
        raise ValueError('review Calc first-paint timer and break semantics')
    marker = 'IMPL_LINK(ScGridWindow, InitiatePageBreaksTimer, Timer*, pTimer, void)'
    first = text.index(marker)
    start = text.index('            // Even setting the same size', first)
    post = text.index('            pDocSh->PostPaint(0, 0, nCurrentTab,', start)
    end = text.index('\n',post)
    return ('#include <rangelst.hxx>\n' + text[:first] + helper + text[first:start] + before
            + text[start:post] + after + text[end:])
