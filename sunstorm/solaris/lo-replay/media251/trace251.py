from pathlib import Path
s=Path('/out/trace.inc').read_text()
i=s.index(' _exit(100+sig);')
s=s[:i]+''' auto show=[](unsigned pc) {
    Dl_info di{};
    dladdr((void*)pc,&di);
    const char *s=di.dli_fname;
    if(s) { for(const char *p=s; *p; ++p) if (*p=='/')s=p+1; }
    printf("%x %s+%lx\\n",pc,s?s:"?",(unsigned long)pc-(unsigned long)di.dli_fbase);
 };
 show(regs[REG_O7]);
 auto sp=(unsigned*)regs[REG_SP];
 for(int i=0;i<5 && sp && ((unsigned)sp & 7)==0;i++){
    show(sp[15]);
    auto prev=(unsigned*)sp[14];
    if(prev<=sp || prev-sp>65536)break;
    sp=prev;
 }
'''+s[i:]
Path('/tmp/lo-sdk251/trace.inc').write_text(s)
