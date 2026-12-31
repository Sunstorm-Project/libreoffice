# SPDX-License-Identifier: MPL-2.0
"""Exercise Motif's spin conversion against a strict single-byte text sink."""
from pathlib import Path
import os
import subprocess
import tempfile

model = Path(__file__).with_name('owned251.hxx').read_text()
measure = model.split('Size measure251(',1)[1].split('return Size(',1)[0]
if 'controlText251(part,text,bytes)' not in measure or 'bytes.getStr()' not in measure:
    raise ValueError('metrics must measure the encoded display text')
start = model.index('static bool controlText251(')
end = model.index('#include "combo-pack251.inc"',start)
code = r"""
#include <algorithm>
#include <cassert>
#include <string>
enum { SPIN251, FIELD251, CHECK251 };
struct Part251 { int kind; bool mask=false,mixed=false; };
struct OUString: std::u16string {
    using std::u16string::basic_string;
    OUString(std::u16string s):std::u16string(s){}
    int getLength() const {return size();}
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
    const OUString units=u"1\u2032 2.50\u2033 3\u00a0cm 4\u202f%";
    assert(controlText251(spin,units,metrics));
    assert(displayText251(spin,units,display));
    assert(display==metrics && display=="1' 2.50\" 3 cm 4 %");
    assert(display.size()==units.size() && units[1]==0x2032);
    assert(!displayText251({FIELD251},units,display));
    assert(!controlText251(spin,u"1\u2603",metrics));
    assert(displayText251({FIELD251,true},u"foo",display) && display=="***");
    assert(displayText251({CHECK251,false,true},u"mixed",display) && display=="[-] mixed");
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'metric'
    subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-Wall','-Wextra','-Werror',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
