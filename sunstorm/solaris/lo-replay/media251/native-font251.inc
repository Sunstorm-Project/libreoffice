/* Share explicit X fonts only between live users on the same Xt display.
   A family-relative request is keyed by the original CDE family atom too.
   XmFontListCopy retains the list, not the underlying XFontStruct. */
#include <X11/Xatom.h>
struct style_font251 {
    struct style_font251 *next;
    Display *owner;
    Atom family;
    char *pattern;
    unsigned refs;
    XFontStruct *font;
    XmFontList list;
};
static struct style_font251 *style_fonts251;
struct font_binding251 {
    XmFontList original;
    struct style_font251 *face;
};
static void drop_face251(struct style_font251 *face) {
    struct style_font251 **link;
    if(--face->refs) return;
    for(link=&style_fonts251;*link!=face;link=&(*link)->next) {}
    *link=face->next;
    XmFontListFree(face->list);
    XFreeFont(face->owner,face->font);
    XtFree(face->pattern);
    XtFree((char *)face);
}
static void release_font251(struct font_binding251 *b) {
    if(!b) return;
    XmFontListFree(b->original);
    drop_face251(b->face);
    XtFree((char *)b);
}
static Atom style_family251(XmFontList list) {
    XmFontContext context;
    XmStringCharSet charset=NULL;
    XFontStruct *source=NULL;
    unsigned long family;
    if(!list || !XmFontListInitFontContext(&context,list)) return None;
    if(XmFontListGetNextFont(context,&charset,&source)) XtFree(charset);
    XmFontListFreeFontContext(context);
    return source && XGetFontProperty(source,XA_FAMILY_NAME,&family) ? family : None;
}
static XFontStruct *open_face251(Display *d,Atom family,const char *pattern) {
    XFontStruct *result=NULL;
    char *name,*spec;
    if(pattern[0]!='@') return XLoadQueryFont(d,pattern);
    name=XGetAtomName(d,family);
    if(!name) return NULL;
    if(strlen(name)<128 && !strpbrk(name,"-*?")) {
        spec=XtMalloc(strlen(pattern)+strlen(name)+4);
        strcpy(spec,"-*-");strcat(spec,name);strcat(spec,pattern+1);
        result=XLoadQueryFont(d,spec);
        XtFree(spec);
    }
    XFree(name);
    return result;
}
static struct style_font251 *acquire_face251(Display *d,XmFontList original,const char *pattern) {
    struct style_font251 *face;
    XFontStruct *font;
    XmFontList list;
    Atom family=None;
    if(pattern[0]=='@' && !(family=style_family251(original))) return NULL;
    for(face=style_fonts251;face;face=face->next)
        if(face->owner==d && face->family==family && !strcmp(face->pattern,pattern)) {
            ++face->refs;
            return face;
        }
    font=open_face251(d,family,pattern);
    if(!font) return NULL;
    list=XmFontListCreate(font,XmFONTLIST_DEFAULT_TAG);
    if(!list) { XFreeFont(d,font);return NULL; }
    face=(struct style_font251 *)XtMalloc(sizeof(*face));
    face->owner=d;face->family=family;face->pattern=XtNewString(pattern);
    face->font=font;face->list=list;face->refs=1;
    face->next=style_fonts251;style_fonts251=face;
    return face;
}
static int font251(Widget w,struct font_binding251 **slot,const char *pattern) {
    struct font_binding251 *b=*slot;
    struct style_font251 *face,*prior=NULL;
    XmFontList original=NULL;
    if(!pattern) {
        if(b) {
            *slot=NULL;
            XtVaSetValues(w,XmNfontList,b->original,NULL);
            release_font251(b);
        }
        return 1;
    }
    if(b && !strcmp(pattern,b->face->pattern)) return 1;
    if(b) original=b->original;
    else XtVaGetValues(w,XmNfontList,&original,NULL);
    if(!original) return 0;
    face=acquire_face251(XtDisplay(w),original,pattern);
    if(!face) return 0;
    if(!b) {
        XmFontList copy=XmFontListCopy(original);
        if(!copy) {drop_face251(face);return 0;}
        *slot=b=(struct font_binding251 *)XtMalloc(sizeof(*b));
        b->original=copy;
    } else prior=b->face;
    b->face=face;
    XtVaSetValues(w,XmNfontList,face->list,NULL);
    if(prior) drop_face251(prior);
    return 1;
}

/* Weld asks for sizes before a dialog has Xt children. Share one unrealized
   resource tree across those forms. Each role is resolved only if queried.
   Once bound, text controls report the list installed on the widget itself. */
struct metric_tree251 {
    Widget shell,panel,label,field,button,list;
    unsigned users;
};
static struct metric_tree251 metric_tree251;
static void close_metrics251(void) {
    Widget shell=metric_tree251.shell;
    unsigned users=metric_tree251.users;
    memset(&metric_tree251,0,sizeof(metric_tree251));
    metric_tree251.users=users;
    if(shell) XtDestroyWidget(shell);
}
static void release_metrics251(void *data) {
    struct metric_tree251 *tree=(struct metric_tree251 *)data;
    if(!--tree->users) close_metrics251();
}
static Widget metric_role251(struct metric_scope251 *scope,int kind) {
    struct metric_tree251 *tree=&metric_tree251;
    Widget *slot;
    WidgetClass type;
    char *name;
    if(!tree->shell) {
        tree->shell=XtVaAppCreateShell("dialog","Office",topLevelShellWidgetClass,display,NULL);
        tree->panel=XtVaCreateWidget("dialog",xmFormWidgetClass,tree->shell,NULL);
    }
    if(!scope->data) {
        ++tree->users;
        scope->data=tree;
        scope->release=release_metrics251;
    }
    switch(kind) {
    case FIELD251: case MULTILINE251: case SPIN251: case COMBO251:
        slot=&tree->field;type=xmTextFieldWidgetClass;name="entry";break;
    case ACTION251: case CHECK251: case RADIO251: case TOGGLE251: case LINK251: case PUSH251:
        slot=&tree->button;type=xmPushButtonWidgetClass;name="button";break;
    case LIST251:
        if(!tree->list) {
            Arg args[2];
            XtSetArg(args[0],XmNselectionPolicy,XmBROWSE_SELECT);
            XtSetArg(args[1],XmNlistSizePolicy,XmCONSTANT);
            tree->list=XmCreateScrolledList(tree->panel,"choices",args,2);
        }
        return tree->list;
    default:
        slot=&tree->label;type=xmLabelWidgetClass;name="label";break;
    }
    if(!*slot) *slot=XtVaCreateWidget(name,type,tree->panel,NULL);
    return *slot;
}
int sst251_text_extent_v1(struct metric_scope251 *scope,void *handle,int kind,
                          const char *pattern,const char *text,int *width,int *height) {
    struct widget_binding251 *binding=(struct widget_binding251 *)handle;
    Widget w=binding?binding->w:NULL;
    struct style_font251 *face=NULL;
    XmFontList list=NULL;
    XmString value;
    Dimension x=0,y=0;
    if(!display || !scope || !text || !width || !height) return 0;
    if(w && (XmIsLabel(w) || XmIsTextField(w) || XmIsText(w) || XmIsList(w) || XmIsScale(w))) {
        XtVaGetValues(w,XmNfontList,&list,NULL);
    } else {
        w=metric_role251(scope,kind);
        XtVaGetValues(w,XmNfontList,&list,NULL);
        if(pattern && list) {
            face=acquire_face251(display,list,pattern);
            if(!face) return 0;
            list=face->list;
        }
    }
    if(!list) return 0;
    /* An empty label still occupies a line. Use a nonempty sample only for
       its height, preserving the zero width of the empty string. */
    value=XmStringCreateLtoR((char *)(*text?text:"Mg"),XmFONTLIST_DEFAULT_TAG);
    if(value) {
        XmStringExtent(list,value,&x,&y);
        XmStringFree(value);
    }
    if(face) drop_face251(face);
    if(!y) return 0;
    *width=*text?x:0;
    *height=y;
    return 1;
}

/* XmList reserves highlight space above and below the rows and shares
   a highlight band between adjacent entries. An enabled highlight has a
   one-pixel gap. Query the widget resources even for an empty list. */
int sst251_list_height_v1(struct metric_scope251 *scope,void *handle,const char *pattern,int rows) {
    struct widget_binding251 *binding=(struct widget_binding251 *)handle;
    Widget w;
    Dimension margin=0,border=0,highlight=0,spacing=0;
    int x,y,band;
    long long total;
    if(rows<=0 || !sst251_text_extent_v1(scope,handle,LIST251,pattern,"",&x,&y)) return 0;
    w=binding?binding->w:metric_role251(scope,LIST251);
    if(!w || !XmIsList(w)) return 0;
    XtVaGetValues(w,XmNlistMarginHeight,&margin,XmNshadowThickness,&border,
                    XmNhighlightThickness,&highlight,XmNlistSpacing,&spacing,NULL);
    band=highlight?highlight+1:0;
    total=2*(margin+border+band)+(long long)rows*y+(long long)(rows-1)*(spacing+band);
    return total>2147483647LL?0:(int)total;
}
