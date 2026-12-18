#include "short251.hxx"
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
#include <hb-ot.h>
int main(int argc, char**argv) {
    assert(argc==2);
    auto blob=hb_blob_create_from_file(argv[1]);
    auto face=hb_face_create(blob,0);
    assert(hb_face_get_glyph_count(face)>10);
    const char* shapers[]={"graphite2","ot","fallback",nullptr};
    std::vector<hb_font_t*> fonts;
    int checks=0,hits=0;
    for(int f=0;f<10;f++) {
        auto font=hb_font_create(face);
        fonts.push_back(font);
        hb_ot_font_set_funcs(font);
        for(auto word: {u"1",u"21",u"42",u"File",u"AV",u"ffi",u"A100",u"0.00",u"Abcdefgh",u"123456789",u"\u00e9",u"\u0633"}) {
            std::u16string s(word);
            auto p=reinterpret_cast<const uint16_t*>(s.data());
            unsigned priorSerial=0;
            for (unsigned pass: {0u,1u,1u,2u,3u,4u,5u}) {
                if (pass==0 || pass==2)hb_font_set_scale(font,900+pass*100,900+pass*100);
                auto b=hb_buffer_create(),ref=hb_buffer_create();
                for(auto buf:{b,ref}){
                    hb_buffer_set_direction(buf,pass==5?HB_DIRECTION_RTL:HB_DIRECTION_LTR);
                    hb_buffer_set_script(buf,HB_SCRIPT_LATIN);
                    hb_buffer_set_language(buf,hb_language_from_string(pass==4?"fr":"en",-1));
                    hb_buffer_set_flags(buf,HB_BUFFER_FLAG_BOT);
                }
                short251::Result r;
                unsigned version=hb_font_get_serial(font);
                bool used=short251::shape(font,b,shapers,p,s.size(),r);
                assert(used==(f<8 && s.size()<=8 && p[0]<127 && pass!=5));
                if(used){
                    bool hit=hb_buffer_get_length(b)==0;
                    assert(hit==((pass==1 || pass==3) && priorSerial==version));
                    priorSerial=version;
                    hits+=hit;
                    hb_buffer_add_utf16(ref,p,s.size(),0,s.size());
                    assert(hb_shape_full(font,ref,nullptr,0,shapers));
                    assert(r.count==hb_buffer_get_length(ref));
                    auto info=hb_buffer_get_glyph_infos(ref,nullptr);
                    auto pos=hb_buffer_get_glyph_positions(ref,nullptr);
                    for(unsigned i=0;i<r.count;i++){
                        assert(info[i].codepoint==r.info[i].codepoint && info[i].cluster==r.info[i].cluster);
                        assert(hb_glyph_info_get_glyph_flags(info+i)==hb_glyph_info_get_glyph_flags(&r.info[i]));
                        assert(!memcmp(&r.positions[i],pos+i,sizeof(*pos)));
                    }
                    checks++;
                }
                hb_buffer_destroy(b);
                hb_buffer_destroy(ref);
            }
        }
    }
    assert(short251::live==8);
    for(auto f:fonts)hb_font_destroy(f);
    assert(short251::live==0);
    hb_face_destroy(face);
    hb_blob_destroy(blob);
    printf("%d comparisons %d hits %zu bytes per bucket\n",checks,hits,sizeof(short251::Bucket));
}
