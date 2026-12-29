# SPDX-License-Identifier: MPL-2.0
"""Generate exact language membership for the sealed SS2 Fontconfig provider."""
from hashlib import sha256
import re
import struct

# Language inventory generated from the pinned Fontconfig fc-lang/fclang.h.
# /*
#  * fontconfig/fc-lang/fclang.tmpl.h
#  *
#  * Copyright © 2002 Keith Packard
#  *
#  * Permission to use, copy, modify, distribute, and sell this software and its
#  * documentation for any purpose is hereby granted without fee, provided that
#  * the above copyright notice appear in all copies and that both that
#  * copyright notice and this permission notice appear in supporting
#  * documentation, and that the name of the author(s) not be used in
#  * advertising or publicity pertaining to distribution of the software without
#  * specific, written prior permission.  The authors make no
#  * representations about the suitability of this software for any purpose.  It
#  * is provided "as is" without express or implied warranty.
#  *
#  * THE AUTHOR(S) DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE,
#  * INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS, IN NO
#  * EVENT SHALL THE AUTHOR(S) BE LIABLE FOR ANY SPECIAL, INDIRECT OR
#  * CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE,
#  * DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
#  * TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR
#  * PERFORMANCE OF THIS SOFTWARE.
#  */

tags = """
aa ab ae af agr aho ak akk am an anp ar arc as ast av ay ayc az-az az-ir ba ban bax be bem
ber-dz ber-ma bg bh bhb bho bi bin bku blt bm bn bo br brx bs bua byn ca ccp ce ch chm chr cjm
ckb cmn co cop crh cs csb cu cv cy da de dmf doi dsb dv dz ecy ee egy eky el en eo es et ett
eu fa fat ff fi fil fj fo fr fur fy ga gd gez gl gmy gn got gu gv ha hak haw he hi hif hit hlu
hmd hne hnn ho hoc hr hsb ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka kaa kab kaw khb
ki kj kk kl km kn ko kok kr ks ku-am ku-iq ku-ir ku-tr kum kv kw kwm ky la lah lb lep lez lg
li lif lij lis ln lo lt lv lzh mag mai mfe mg mh mhr mi mid miq mjw mk ml mn-cn mn-mn mni mnw
mo mr mro ms mt my na nan nb nds ne ng nhn niu nl nn nnp no nqo nr nso nv ny oc om or os osa
ota otk oui pa pa-pk pal pap-an pap-aw peo pgd pgl phn pl ps-af ps-pk pt qu quz raj rhg rif rm
rn ro ru rw sa sah sam sat sc sco sd se sel sg sgs sh shn shs si sid sk sl sm sma smj smn sms
sn so sog sq sr ss st su sux suz sv sw syr szl ta tbw tcy tdd te tg th the ti-er ti-et tig tk
tl tn to tpi tr ts tt tw txg ty tyv ug uga uk und-zmth und-zsye unm ur uz vai ve vi vo vot wa
wae wal wen wo xag xco xcr xh xlc xld xmr xna xpr xsa xzh yap yi yo yue yuw za zh-cn zh-hk
zh-mo zh-sg zh-tw zkt zu
""".split()


def verify_source(root):
    header = (root/'fc-lang/fclang.h').read_text()
    if (sha256((root/'src/fclang.c').read_bytes()).hexdigest() !=
            'dbb65a129037b9fb883398daab2ce7cafc072198522b3c07e56b4332e6a1ad64'
            or re.findall(r'#define NUM_LANG_CHAR_SET\s+(\d+)',header) != ['339']
            or re.findall(r'\{ "([^"]+)",\s*\{ FC_REF_CONSTANT,',header) != tags):
        raise ValueError('review FcGetLangs and regenerate SS2 language inventory')


def tables():
    # The third base-27 digit is zero for a two-letter tag.
    if len(tags)!=339 or tags!=sorted(set(tags)):
        raise ValueError('invalid SS2 tag order')
    codes = []
    regional = []
    for tag in tags:
        if re.fullmatch('[a-z]{2,3}',tag):
            a,b,c = [ord(x)-96 for x in tag.ljust(3,'`')]
            codes.append((a*27+b)*27+c)
        elif re.fullmatch('[a-z]{2,3}-[a-z]{2,4}',tag):
            regional.append(tag)
        else:
            raise ValueError(tag)
    return codes,regional


def verify_images(provider, desktop):
    # The target provider uses 32-byte FcLangCharSet records. Bind the
    # generated selection to that table, even after ELF layout changes.
    data = provider.bytes('.rodata')
    start = data.index(b'aa'+bytes(14)+bytes([255])*4)
    block = data[start:start+32*len(tags)]
    if (sha256(block).hexdigest()!='fc4cca31ff2f7445cc3af86e6f055080c1307e4a16e750758f63acbbf49cf119'
            or any(block[32*i:32*i+16]!=tag.encode().ljust(16,b'\0') for i,tag in enumerate(tags))):
        raise ValueError('wrong SPARC Fontconfig language inventory')
    codes,regional = tables()
    ro = desktop.bytes('.rodata')
    for table in (struct.pack('>'+str(len(codes))+'H',*codes),
                  b'\0'.join(s.encode() for s in regional)+b'\0'):
        if ro.count(table)!=1:
            raise ValueError('missing or duplicate desktop language table')


def specialize(text):
    begin = text.index('    bool knownLanguage251(')
    end = text.index('    OString mapToFontConfigLangTag(',begin)
    if text[begin:end].count('FcGetLangs()')!=1:
        raise ValueError('review desktop language queries')
    codes,regional = tables()
    return text[:begin]+r'''    bool knownLanguage251(const char* tag)
    {
        // Only the provider's compiled vocabulary is immutable. Installed
        // faces, configuration and language preferences remain dynamic.
        static constexpr unsigned short codes[] = {CODES251};
        static constexpr char regional[] = "REGIONAL251";
        const auto length = std::strlen(tag);
        if (length > 3)
        {
            for (auto p = regional; *p; p += std::strlen(p) + 1)
                if (std::strcmp(p, tag) == 0)
                    return true;
            return false;
        }
        if (length < 2)
            return false;
        unsigned key = 0;
        for (unsigned i = 0; i < 3; ++i)
        {
            key *= 27;
            if (i < length)
            {
                if (tag[i] < 'a' || tag[i] > 'z')
                    return false;
                key += tag[i] - 'a' + 1;
            }
        }
        return std::binary_search(std::begin(codes), std::end(codes), key);
    }

'''.replace('CODES251',','.join(map(str,codes))).replace('REGIONAL251',r'\0'.join(regional)+r'\0')+text[end:]
