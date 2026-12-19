"""Load slide sorter visibility per view and leave untouched settings alone."""
from pathlib import Path
import re
import sys


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def adapt(folder):
    header = folder/'SlideSorterModule.hxx'
    source = folder/'SlideSorterModule.cxx'
    h, s = header.read_text(), source.read_text()
    member = '    ::std::set<OUString> maActiveMainViewContainer;'
    h = once(h, member, member+'''
    void LoadVisibility(const OUString& rsMainViewURL);
    unsigned mnLoadedViews = 0;
    unsigned mnSavedViews = 0;''')
    key = 'officecfg::Office::Impress::MultiPaneGUI::SlideSorterBar::Visible::'
    first = s.index('    if ('+key)
    end = s.index('\n\n', first)
    initial = s[first:end]
    s = s[:first]+s[end+2:]
    first = s.index('    auto xChanges = ', s.index('void SlideSorterModule::SaveResourceState()'))
    end = s.index('\n}', first)
    save = s[first:end].splitlines()
    entries = re.findall(r'    if \((.*?)\)\n        AddActiveMainView\((.*?)\);', initial, re.S)
    if len(entries) != 6 or len(save) != 8 or save[-1].strip() != 'xChanges->commit();':
        raise ValueError('unexpected slide sorter settings')
    load, current, write = [], [], []
    for i, (condition, url) in enumerate(entries):
        prop = condition.split('::get()', 1)[0]
        if not prop.startswith(key) or save[i+1].strip() != (
                prop+'::set(IsResourceActive('+url+'),xChanges);'):
            raise ValueError(url)
        bit = str(1 << i)+'u'
        # A failed read leaves the view uninitialized so it can be retried.
        load.append(f'''    if (rsMainViewURL == {url} && !(mnLoadedViews & {bit}))
    {{
        if ({condition})
        {{
            AddActiveMainView(rsMainViewURL);
            mnSavedViews |= {bit};
        }}
        mnLoadedViews |= {bit};
    }}''')
        current.append(f'''    if ((mnLoadedViews & {bit}) && IsResourceActive({url}))
        active |= {bit};''')
        write.append(f'''    if (changed & {bit})
        {prop}::set(bool(active & {bit}), xChanges);''')
    body = ['    unsigned active = 0;', *current,
            '    const unsigned changed = active ^ mnSavedViews;',
            '    if (!changed) return;', save[0], *write, save[-1],
            '    mnSavedViews = active;']
    s = s[:first]+'\n'.join(body)+s[end:]
    anchor = '    return (maActiveMainViewContainer.find(rsMainViewURL) != maActiveMainViewContainer.end());'
    method = 'bool SlideSorterModule::IsResourceActive ('
    s = once(s, method, 'void SlideSorterModule::LoadVisibility(const OUString& rsMainViewURL)\n{\n'
             +'\n'.join(load)+'\n}\n\n'+method)
    s = once(s, anchor, '    LoadVisibility(rsMainViewURL);\n'+anchor)
    switch = '    if (maActiveMainViewContainer.find(msCurrentMainViewURL)'
    s = once(s, switch, '    LoadVisibility(msCurrentMainViewURL);\n'+switch)
    # Requests can precede HandleMainViewSwitch. Record the original value
    # first so an automatic activation or a reverted toggle writes nothing.
    s = once(s, '        if (bActivation)', '''        if (IsResourceActive(aCenterViews[0]->getResourceURL()) == bActivation)
            return;
        if (bActivation)''')
    header.write_text(h)
    source.write_text(s)


if __name__ == '__main__':
    adapt(Path(sys.argv[1])/'sd/source/ui/framework/module')
