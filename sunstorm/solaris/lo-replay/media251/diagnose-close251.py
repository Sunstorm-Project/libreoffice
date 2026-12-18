"""Create a diagnostic-only plugin source for uncaught UNO exceptions."""
from pathlib import Path
s=Path('native-panel.cxx').read_text()
marker='    if(bar) { if(!check) return 0; visible251=check; }'
assert s.count(marker)==1
s='#include <exception>\n'+s.replace(marker,marker+"""
    static std::terminate_handler previous=std::set_terminate([] {
        if(std::current_exception()) {
            try { throw; }
            catch(const css::uno::Exception& ex) {
                fprintf(stderr,"Uncaught UNO message: %s\\n",
                    OUStringToOString(ex.Message,RTL_TEXTENCODING_UTF8).getStr());
            } catch(...) {}
        }
        previous();
    });
    fprintf(stderr,"panel update bar=%p parent=%lu count=%u\\n",
        static_cast<void*>(bar),parent,unsigned(panels.size()));""")
Path('trace-panel.cxx').write_text(s)
