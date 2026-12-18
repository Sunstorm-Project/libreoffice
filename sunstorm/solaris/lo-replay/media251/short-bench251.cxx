#include "short251.hxx"
#include <hb-ot.h>
#include <cassert>
#include <ctime>
#include <cstdio>
#include <string>
int main(int argc,char**argv) {
    assert(argc==2);
    auto blob=hb_blob_create_from_file(argv[1]);
    auto face=hb_face_create(blob,0);
    auto font=hb_font_create(face);
    hb_ot_font_set_funcs(font);
    auto b=hb_buffer_create();
    const char* shapers[]={"graphite2","ot","fallback",nullptr};
    for (unsigned span:{1u,4u,32u}){
        unsigned baseline=0;
        for(bool cache:{false,true}){
            auto start=std::clock();
            unsigned accum=0,hits=0;
            for(unsigned i=0;i<60000;i++){
                std::string s=std::to_string(100+i%span);
                uint16_t text[3]={uint16_t(s[0]),uint16_t(s[1]),uint16_t(s[2])};
                hb_buffer_clear_contents(b);
                hb_buffer_set_direction(b,HB_DIRECTION_LTR);
                hb_buffer_set_script(b,HB_SCRIPT_LATIN);
                hb_buffer_set_language(b,hb_language_from_string("en",-1));
                short251::Result r;
                if(cache && short251::shape(font,b,shapers,text,3,r)){
                    assert(r.count==3);
                    hits+=!hb_buffer_get_length(b);
                    accum+=r.positions[2].x_advance+r.info[2].codepoint;
                }else {
                    hb_buffer_add_utf16(b,text,3,0,3);
                    if(!hb_shape_full(font,b,nullptr,0,shapers))return 2;
                    accum+=hb_buffer_get_glyph_positions(b,nullptr)[2].x_advance+
                           hb_buffer_get_glyph_infos(b,nullptr)[2].codepoint;
                }
            }
            if(!cache)baseline=accum;
            assert(baseline==accum);
            printf("span %u cache %u hits %u cpu_ms %.2f\n",span,cache,hits,1000.*(std::clock()-start)/CLOCKS_PER_SEC);
        }
    }
    hb_buffer_destroy(b);
    hb_font_destroy(font);
    hb_face_destroy(face);
    hb_blob_destroy(blob);
}
