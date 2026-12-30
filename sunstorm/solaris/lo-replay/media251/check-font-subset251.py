# SPDX-License-Identifier: MPL-2.0
"""Run the generated SPARC API bridge with native host archives and fonts."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/'font-subset251.py'))
header,sub,hb,prefix,*fonts = map(Path,sys.argv[1:])
if not fonts:
    raise ValueError('pass preprocessed target declarations, two nm files, host prefix and fonts')
token,loader,provider = api['bridge'](header.read_text(),sub.read_text(),hb.read_text())
assert token == api['entry']
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    lib = prefix/'lib'
    static = lib/'libharfbuzz-subset.a'
    flags = ['c++','-std=c++17','-O1','-I'+str(prefix/'include/harfbuzz'),'-I'+temp,
             '-fsanitize=address,undefined','-fno-sanitize-recover=all']
    def run(*args):
        subprocess.run(args,check=True,cwd=root)
    (root/'provider.cxx').write_text(provider)
    (root/'loader.cxx').write_text(loader)
    (root/'osl').mkdir()
    (root/'osl/module.hxx').write_text(r"""
#include <dlfcn.h>
#include <cassert>
#include <string_view>
#define SAL_LOADMODULE_NOW RTLD_NOW
namespace osl {
int attempts=0,opens=0;
class Module {
    void* h=nullptr;
public:
    bool loadRelative(void(*)(),const char* name,int flags) {
        assert(std::string_view(name)=="libsstsubset.so");
        ++attempts;
        h=dlopen("./libsstsubset.so", flags|RTLD_LOCAL);
        if (h) ++opens;
        return h;
    }
    ~Module() { if(h) dlclose(h); }
    void* getFunctionSymbol(const char* name) { return dlsym(h,name); }
    void release() { h=nullptr; }
};
}
""")
    (root/'test.cxx').write_text(r"""
#include <hb-subset.h>
#include <cassert>
#include <cstdio>
#ifdef BRIDGE
namespace osl { extern int attempts,opens; }
#endif
int main(int argc,char** argv) {
    assert(argc==3);
    auto* blob=hb_blob_create_from_file_or_fail(argv[1]);
    assert(blob);
    auto* face=hb_face_create(blob,0);
    assert(hb_face_get_glyph_count(face)>1);
#ifdef BRIDGE
    assert(!osl::attempts);
    auto* absent=hb_subset_input_create_or_fail();
    assert(!absent);
    hb_subset_input_destroy(absent);
    assert(osl::attempts==1 && !osl::opens);
    assert(std::rename("wrong.so","libsstsubset.so")==0);
    assert(!hb_subset_input_create_or_fail());
    assert(osl::attempts==2 && osl::opens==1);
    assert(std::rename("right.so","libsstsubset.so")==0);
#endif
    for (int i=0;i<2;++i) {
        auto* input=hb_subset_input_create_or_fail();
        assert(input);
        auto* ids=hb_subset_input_glyph_set(input);
        hb_set_add_range(ids,0,12+i);
        hb_subset_input_set_flags(input,HB_SUBSET_FLAGS_NO_HINTING);
        if (hb_ot_var_has_data(face)) {
            assert(hb_subset_input_pin_all_axes_to_default(input,face));
            unsigned count=1;
            hb_ot_var_axis_info_t axis{};
            hb_ot_var_get_axis_infos(face,0,&count,&axis);
            assert(count==1 && hb_subset_input_pin_axis_location(input,face,axis.tag,axis.default_value));
        }
        hb_face_t* output;
        if (i==0) {
            output=hb_subset_or_fail(face,input);
        } else {
            auto* plan=hb_subset_plan_create_or_fail(face,input);
            assert(plan && hb_subset_plan_old_to_new_glyph_mapping(plan));
            output=hb_subset_plan_execute_or_fail(plan);
            hb_subset_plan_destroy(plan);
        }
        assert(output);
        hb_subset_input_destroy(input);
        hb_face_destroy(face);
        face=output;
        assert(hb_face_get_glyph_count(face)>1);
        auto* result=hb_face_reference_blob(face);
        unsigned length=0;
        const char* bytes=hb_blob_get_data(result,&length);
        assert(length);
        FILE* f=std::fopen(argv[2],i?"ab":"wb");
        assert(f && std::fwrite(bytes,1,length,f)==length);
        std::fclose(f);
        hb_blob_destroy(result);
    }
    hb_face_destroy(face);
    hb_blob_destroy(blob);
#ifdef BRIDGE
    assert(osl::attempts==3 && osl::opens==2);
    assert(std::rename("libsstsubset.so","right.so")==0);
#endif
}
""")
    run(*flags,'-fPIC','-shared','provider.cxx',static,'-o','right.so')
    run(*flags,'test.cxx',static,'-L'+str(lib),'-lharfbuzz','-o','control')
    run(*flags,'-DBRIDGE','test.cxx','loader.cxx','-L'+str(lib),'-lharfbuzz','-o','trial')
    for path in fonts:
        # A valid image with no matching provider factory.
        (root/'wrong.so').symlink_to(lib/'libharfbuzz.dylib')
        for mode in ('control','trial'):
            run('./'+mode,path.resolve(),mode+'.bin')
        assert (root/'trial.bin').read_bytes()==(root/'control.bin').read_bytes()
        print(path.name,(root/'trial.bin').stat().st_size,'bytes matched over two exports')
