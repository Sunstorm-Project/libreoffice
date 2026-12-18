from pathlib import Path
s=Path('native-panel.c').read_text()
def change(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
change('static Display *display;', '''static Display *display;
static Display *owner;
static Colormap roleMap;
static XColor roles[7];
__attribute__((visibility("hidden")))
int rolePixel251(Colormap map,unsigned red,unsigned green,unsigned blue,unsigned long *pixel) {
    unsigned i;
    if(!display || display!=owner || !roleMap || map!=roleMap) return 0;
    for(i=0;i<7;i++) {
        if((roles[i].red>>8)==red && (roles[i].green>>8)==green && (roles[i].blue>>8)==blue) {
            *pixel=roles[i].pixel;
            return 1;
        }
    }
    return 0;
}''')
change('    static Display *owner;', '')
change('    display=NULL;', '    display=NULL; owner=NULL; roleMap=0;')
change('        XtDestroyWidget(shell);\n        owner=display;', '''        if(getenv("SST251_FILL")) {
            roleMap=cmap;
            memcpy(roles,colors,sizeof(roles));
            palette[0]=((unsigned)(colors[0].red>>8)<<16) |
                       ((unsigned)(colors[0].green>>8)<<8) | (colors[0].blue>>8);
            if(getenv("SST251_FILL_TRACE"))
                fprintf(stderr,"role251 face=%06x pixel=%lu\\n",palette[0],roles[0].pixel);
        }
        XtDestroyWidget(shell);
        owner=display;''')
Path('fill-widget251.c').write_text(s)
