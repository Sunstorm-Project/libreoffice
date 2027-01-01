# SPDX-License-Identifier: MPL-2.0
"""Exercise Motif's spin and format label conversion against a strict single-byte text sink."""
from pathlib import Path
import os
import json
import subprocess
import tempfile
import sys
from xml.etree import ElementTree as ET

model = Path(__file__).with_name('owned251.hxx').read_text()
combo = Path(__file__).with_name('combo-pack251.inc').read_text()
if 'controlText251(p,p.options[i].m_sItem,bytes)' not in combo or 'comboEntry251(p,p.text,p.choice)' not in combo or 'if(encode(text,c.current))' not in combo:
    raise ValueError('separate option display conversion from editable path encoding')
# The mixed mark is painted on the indicator, never inside the caption.
native=Path(__file__).with_name('native-form251.inc').read_text()
paint=Path(__file__).with_name('native-mixed251.inc').read_text()
if ('p.mixed?2:int(p.active)' not in model or
        'items[i].checked==2) mixed_state251(ops->handle,1)' not in native or
        'mixed_state251(f->layout[i].ops->handle,a->checked==2)' not in native or
        'XmNindicatorSize' not in paint or 'XFillRectangle(display,XtWindow(w)' not in paint):
    raise ValueError('review native mixed indicator creation, update and drawing')
measure = model.split('Size measure251(',1)[1].split('return Size(',1)[0]
if 'controlText251(part,text,bytes)' not in measure or 'bytes.getStr()' not in measure:
    raise ValueError('metrics must measure the encoded display text')
start = model.index('static bool controlText251(')
end = model.index('#include "combo-pack251.inc"',start)
code = r"""
#include <algorithm>
#include <cassert>
#include <string>
enum { SPIN251, FIELD251, CHECK251, COMBO251 };
struct Part251 { int kind; bool mask=false,mixed=false,edit=false; };
struct OUString: std::u16string {
    using std::u16string::basic_string;
    OUString(std::u16string s):std::u16string(s){}
    int getLength() const {return size();}
    int indexOf(char16_t c) const {auto i=find(c);return i==npos?-1:int(i);}
    OUString replace(char16_t a,char16_t b) const {
        OUString copy=*this;
        std::replace(copy.begin(),copy.end(),a,b);
        return copy;
    }
};
OUString operator ""_ustr(const char16_t* p,size_t size){return OUString(p,size);}
using OString=std::string;
static bool encode(const OUString& text,OString& bytes) {
    if(std::any_of(text.begin(),text.end(),[](char16_t c){return c>127 || !c;})) return false;
    bytes.assign(text.begin(),text.end());
    return true;
}
""" + model[start:end] + r"""
int main() {
    OString display,metrics;
    const Part251 spin{SPIN251};
    const Part251 combo{COMBO251};
    const OUString label=u"Word 97\u20132003";
    assert(controlText251(combo,label,display) && display=="Word 97-2003");
    assert(label[7]==0x2013);
    assert(!controlText251({COMBO251,false,false,true},label,display));
    assert(!controlText251({FIELD251},label,display));
    assert(!controlText251(combo,u"unknown \u2603",display));
    const OUString units=u"1\u2032 2.50\u2033 3\u00a0cm 4\u202f%";
    assert(controlText251(spin,units,metrics));
    assert(displayText251(spin,units,display));
    assert(display==metrics && display=="1' 2.50\" 3 cm 4 %");
    assert(display.size()==units.size() && units[1]==0x2032);
    assert(!displayText251({FIELD251},units,display));
    assert(!controlText251(spin,u"1\u2603",metrics));
    assert(displayText251({FIELD251,true},u"foo",display) && display=="***");
    assert(displayText251({CHECK251,false,true},u"mixed",display) && display=="mixed");
}
"""
if len(sys.argv)==2:
    labels=[v.text for v in ET.parse(sys.argv[1]).iter("value") if v.text and v.get("{http://www.w3.org/XML/1998/namespace}lang")=="en-US"]
    assert "Word 97–2003" in labels and "Excel 97–2003" in labels
    cases=['assert(controlText251(combo,u'+json.dumps(v)+',display) && display=='+
           json.dumps(v.replace("–","-"))+');' for v in labels]
    code=code.replace('    assert(label[7]', '\n'.join(cases)+'\n    assert(label[7]')
    print('installed format labels',len(labels), 'with en dash',sum('–' in v for v in labels))
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'metric'
    subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-Wall','-Wextra','-Werror',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
