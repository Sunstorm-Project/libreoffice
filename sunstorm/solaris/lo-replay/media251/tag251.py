from pathlib import Path
import xml.etree.ElementTree as ET
import re
p=Path('/src/i18nlangtag/source/languagetag/languagetag.cxx')
root=ET.parse('/tmp/check/instdir/share/liblangtag/language-subtag-registry.xml')
codes={x.findtext('subtag') for x in root.findall('language') if x.find('deprecated') is None and x.find('preferred-value') is None}
# CLDR aliases can remap a current subtag, e.g. cnr -> sr-ME.
aliases=ET.parse('/tmp/check/instdir/share/liblangtag/common/supplemental/supplementalMetadata.xml')
codes -= {x.get('type') for x in aliases.iter('languageAlias')}
codes -= set('cnr prs sh swc tl xsj'.split())
bits=bytearray((26**2+26**3+7)//8)
for c in codes:
 if not re.fullmatch('[a-z]{2,3}',c) or c=='qlt':continue
 i=0
 for ch in c:i=i*26+ord(ch)-97
 if len(c)==3:i+=676
 bits[i//8]|=1<<(i%8)
print(sum(b.bit_count() for b in bits),'plain public subtags')
s=p.read_text()
anchor='LanguageTag::PrivateUse ePrivateUse )\n{\n    bool bValid = false;'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
    // Only already canonical public language codes from the bundled registry.
    // All other spellings, private use and compound tags go to liblangtag.
    if (!lt_tag_parse_disabled && (rString.getLength() == 2 || rString.getLength() == 3))
    {
        static constexpr unsigned char known[] = {'''+','.join(map(str,bits))+'''};
        unsigned index = 0;
        bool plain = true;
        for (sal_Int32 i = 0; i < rString.getLength(); ++i)
        {
            const auto ch = rString[i];
            if (ch < u'a' || ch > u'z') { plain = false; break; }
            index = index * 26 + (ch - u'a');
        }
        if (rString.getLength() == 3) index += 676;
        if (plain && (known[index / 8] & (1u << (index % 8))))
        {
            if (o_pCanonicalized) *o_pCanonicalized = rString;
            return true;
        }
    }''')
Path('tag251.cxx').write_text(s)
