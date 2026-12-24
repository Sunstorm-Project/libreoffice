# SPDX-License-Identifier: MPL-2.0
"""Bind the existing detached group reader to packaged toolbar modes."""
from pathlib import Path
import sys


def edit(path, *changes):
    text = path.read_text()
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError(('review toolbar reader', old))
        text = text.replace(old,new)
    path.write_text(text)


def apply(root):
    edit(root/'components.cxx',
         ('''            } else {
                parseXcuFile(url,layer,*this,nullptr,nullptr,nullptr);''',
          '''            } else if (url.endsWith("/org.openoffice.Office.UI.ToolbarMode.optional")) {
                rtl::Reference<XcuParser> parser(new XcuParser(layer, *this, nullptr, nullptr, nullptr));
                rtl::Reference<ParseManager> manager(new ParseManager(url, parser));
                parser->sourceFile251 = manager->source251();
                if (!manager->parse(nullptr))
                    throw css::uno::RuntimeException("incomplete toolbar modes " + url);
            } else {
                parseXcuFile(url,layer,*this,nullptr,nullptr,nullptr);'''))
    edit(root/'xcuparser.cxx',
         ('bool fields251 = false, factory251 = false;',
          'bool fields251 = false, factory251 = false, mode251 = false;'),
         ('''|| attrLn == "sst-factory251")) {
            factory251 =''',
          '''|| attrLn == "sst-factory251"
                || attrLn == "sst-mode251")) {
            mode251 = attrLn == "sst-mode251";
            factory251 ='''),
         ('|| (factory251 && op != OPERATION_REPLACE)',
          '''|| mode251 != (tmpl->getTemplateName() == u"org.openoffice.Office.UI.ToolbarMode:ModeEntry")
                    || (mode251 && !reader.getUrl().endsWith("/org.openoffice.Office.UI.ToolbarMode.optional"))
                    || ((factory251 || mode251) && op != OPERATION_REPLACE)'''),
         ('&& tmpl->getTemplateName() != u"org.openoffice.Setup:Factory"))',
          '''&& tmpl->getTemplateName() != u"org.openoffice.Setup:Factory"
            && tmpl->getTemplateName() != u"org.openoffice.Office.UI.ToolbarMode:ModeEntry"))'''))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
