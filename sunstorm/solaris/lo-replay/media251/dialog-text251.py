"""Adapt static UI punctuation to Solaris C-locale core fonts before substitution."""
from pathlib import Path
import re
import sys

punctuation = str.maketrans({'“':'"', '”':'"', '’':"'", '‘':"'", '…':'...', '–':'-', '—':'--'})
prop = re.compile(r'(<property\b(?=[^>]*\btranslatable="yes")(?=[^>]*\bname="(?:text|secondary-text|label|title)")[^>]*>)([^<]*)(</property>)')
def adapt(source):
    return prop.sub(lambda m:m[1]+m[2].translate(punctuation)+m[3],source)

if __name__=='__main__':
    root=Path(sys.argv[1])
    assert (root/'sfx/ui/querysavedialog.ui').is_file()
    changed=0
    for path in root.rglob('*.ui'):
        s=path.read_text()
        if 'class="GtkDialog"' not in s and 'class="GtkMessageDialog"' not in s: continue
        t=adapt(s)
        if s!=t:
            path.write_text(t)
            changed+=1
    print('Dialogs with C locale punctuation:',changed)
