"""Compile the bundled Calc cell styles. Custom XML still uses the ODS importer."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

style = '{urn:oasis:names:tc:opendocument:xmlns:style:1.0}'
fo = '{urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0}'
office = '{urn:oasis:names:tc:opendocument:xmlns:office:1.0}'


def require(condition, what):
    if not condition:
        raise ValueError(what)


def color(value):
    if value is None:
        return '-1'
    require(re.fullmatch('#[a-fA-F0-9]{6}', value), value)
    return '0x'+value[1:]


def compile_styles(xml):
    root = ET.fromstring(xml)
    require(root.tag == office+'styles' and not root.attrib, root.tag)
    names = {'Default'}
    rows = []
    for element in root:
        props = dict(element.attrib)
        name, parent = props.pop(style+'name'), props.pop(style+'parent-style-name')
        require(element.tag == style+'style' and props == {style+'family': 'table-cell'}
                and name not in names and parent in names and re.fullmatch('[A-Za-z0-9 ]+', name), name)
        names.add(name)
        attrs = {}
        for child in element:
            require(child.tag in (style+'text-properties', style+'table-cell-properties')
                    and not len(child) and attrs.keys().isdisjoint(child.attrib), name)
            attrs.update(child.attrib)
        def scripts(key):
            value = attrs.pop(fo+key, None)
            for suffix in ('-asian', '-complex'):
                require(attrs.pop(style+key+suffix, None) == value, (name,key))
            return value
        size = scripts('font-size')
        require(not size or re.fullmatch('[1-9][0-9]?pt', size), name)
        twips = int(size[:-2])*20 if size else 0
        bold = {None: -1, 'normal': 0, 'bold': 1}[scripts('font-weight')]
        italic = {None: -1, 'normal': 0, 'italic': 1}[scripts('font-style')]
        fg, bg = color(attrs.pop(fo+'color', None)), color(attrs.pop(fo+'background-color', None))
        line = attrs.pop(style+'text-underline-style', None)
        require(line in (None, 'solid'), name)
        if line:
            require(attrs.pop(style+'text-underline-width', 'auto') == 'auto'
                    and attrs.pop(style+'text-underline-color', 'font-color') == 'font-color', name)
        border = attrs.pop(fo+'border', None)
        require(border in (None, '0.75pt solid #808080') and not attrs, (name, attrs))
        rows.append(f'    {{ u"{name}", u"{parent}", {fg}, {bg}, {twips}, {bold}, {italic}, '
                    f'{int(bool(line))}, {int(bool(border))} }},')
    require(rows and ')styles251"' not in xml and '\r' not in xml, 'Unexpected style input')
    return ('static constexpr char bundled251[] = R"styles251('+xml+')styles251";\n'
            'static constexpr Style251 styles251[] = {\n'+'\n'.join(rows)+'\n};\n')


def adapt(root):
    folder = root/'sc/source/ui/docshell'
    xml = (root/'sc/res/xml/styles.xml').read_bytes().decode('utf-8')
    body = Path(__file__).with_name('calc-styles.inc').read_text()
    require(body.count('// Generated cell styles') == 1, 'style table marker')
    body = body.replace('// Generated cell styles', compile_styles(xml))
    edits = {}
    for unit, end in [('docsh2', '\n    }\n\n    //  SetDocumentModified'),
                      ('docsh', '\n\n            bRet = LoadXML')]:
        p = folder/(unit+'.cxx')
        text = p.read_text()
        key = '/* Create styles that are imported through Orcus */'
        require(text.count(key) == 1, unit)
        a = text.index(key)
        b = text.index(end, a)
        require(text[a:b].count('pOrcus->importODS_Styles') == 1
                and text[a:b].count('setAllParaStandard()') == 1, unit)
        text = text[:a]+'loadCalcStyles251(*m_pDocument);'+text[b:]
        prefix = 'class ScDocument;\nvoid loadCalcStyles251(ScDocument&);\n'
        edits[p] = prefix+text+ ('\n'+body if unit == 'docsh2' else '')
    p = folder/'impex.cxx'
    text = p.read_text()
    a = text.index('        static ::osl::Module aModule;', text.index('ScFormatFilterPlugin &ScFormatFilter::Get()'))
    b = text.index('#else', a)
    require('return static_cast<ScFormatFilterPlugin*>(nullptr);' in text[a:b], 'filter lookup')
    edits[p] = '#include <com/sun/star/uno/DeploymentException.hpp>\n'+text[:a]+'''        osl::Module module;
        if (!module.loadRelative(&thisModule, sFilterLib))
            throw css::uno::DeploymentException(u"Cannot load "_ustr + sFilterLib);
        auto create = reinterpret_cast<FilterFn>(module.getFunctionSymbol("ScFilterCreate"));
        if (!create)
            throw css::uno::DeploymentException(u"Missing ScFilterCreate in "_ustr + sFilterLib);
        auto result = create();
        if (!result)
            throw css::uno::DeploymentException(u"ScFilterCreate returned no filter"_ustr);
        module.release();
        return result;
'''+text[b:]
    for p, text in edits.items():
        p.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
