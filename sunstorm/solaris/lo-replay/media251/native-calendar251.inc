/* The document backend computes civil dates. Motif owns navigation and selection. */
int sst251_calendar_v1(void) { return 1; }
#include <time.h>
struct calendar_ui251 {
    Widget month,nav[2],days[42];
    struct calendar251 shown;
};
static void update_calendar251(Widget panel,struct item251 *a) {
    struct calendar_ui251 *ui=NULL;
    const struct calendar251 *cal=(const struct calendar251 *)a->text;
    int i,previous,selected;
    char text[32];
    XtVaGetValues(panel,XmNuserData,&ui,NULL);
    previous=ui->shown.offset+ui->shown.day-1;
    selected=cal->offset+cal->day-1;
    if(ui->shown.year!=cal->year || ui->shown.month!=cal->month) {
        sprintf(text,"%04d-%02d",cal->year,cal->month);
        label251(ui->month,text);
        XtSetSensitive(ui->nav[0],cal->year!=1 || cal->month!=1);
        XtSetSensitive(ui->nav[1],cal->year!=9999 || cal->month!=12);
    }
    if(ui->shown.offset!=cal->offset || ui->shown.count!=cal->count) {
        for(i=0;i<42;i++) {
            int day=i+1-cal->offset;
            Boolean valid=day>0 && day<=cal->count;
            if(valid) sprintf(text,"%2d",day); else strcpy(text,"  ");
            label251(ui->days[i],text);
            XtSetSensitive(ui->days[i],valid);
        }
    }
    if(previous!=selected) {
        if(previous>=0) XtVaSetValues(ui->days[previous],XmNshowAsDefault,0,NULL);
        XtVaSetValues(ui->days[selected],XmNshowAsDefault,1,NULL);
    }
    ui->shown=*cal;
}
static void sync_change251(struct form251 *,int,int);
static int calendar_action251(KeySym sym,int cell) {
    switch(sym) {
    case XK_Left: return CAL_LEFT251;
    case XK_Right: return CAL_RIGHT251;
    case XK_Up: return CAL_UP251;
    case XK_Down: return CAL_DOWN251;
    case XK_Home: return CAL_HOME251;
    case XK_End: return CAL_END251;
    case XK_Prior: return CAL_PREV251;
    case XK_Next: return CAL_NEXT251;
    case XK_Return: case XK_KP_Enter: return CAL_ACCEPT251+cell;
    default: return 0;
    }
}
static void calendar_key251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct binding251 *b=(struct binding251*)data;
    struct form251 *f=b->form;
    struct calendar_ui251 *ui=NULL;
    int action,cell=0,i=b->index,ok;
    if(!*dispatch || event->type!=KeyPress || (event->xkey.state&(ShiftMask|ControlMask|Mod1Mask)) ||
       !attached_form251(f) || f->result!=-2 || f->updating || !XtIsSensitive(w)) return;
    XtVaGetValues(w,XmNuserData,&cell,NULL);
    action=calendar_action251(XLookupKeysym(&event->xkey,0),cell);
    if(!action) return;
    *dispatch=False;
    ok=f->change(f->model,i,NULL,action);
    sync_change251(f,1,ok);
    if(action>=CAL_ACCEPT251 || !attached_form251(f) || f->result!=-2) return;
    XtVaGetValues(f->widgets[i],XmNuserData,&ui,NULL);
    XmProcessTraversal(ui->days[ui->shown.offset+ui->shown.day-1],XmTRAVERSE_CURRENT);
}
static void release_calendar251(Widget w,XtPointer data,XtPointer unused) {
    XtFree(data);
}
static Widget create_calendar251(Widget parent,struct item251 *a,struct binding251 *b) {
    struct calendar_ui251 *ui=(struct calendar_ui251 *)XtCalloc(1,sizeof(*ui));
    Widget panel=XtVaCreateManagedWidget("calendar",xmRowColumnWidgetClass,parent,
        XmNorientation,XmVERTICAL,XmNuserData,ui,XmNspacing,1,NULL);
    Widget row=XtVaCreateManagedWidget("navigation",xmRowColumnWidgetClass,panel,
        XmNorientation,XmHORIZONTAL,NULL);
    int i;
    XtAddCallback(panel,XmNdestroyCallback,release_calendar251,(XtPointer)ui);
    for(i=0;i<2;i++) {
        Widget nav=XtVaCreateManagedWidget(i?"next":"previous",xmArrowButtonWidgetClass,row,
            XmNarrowDirection,i?XmARROW_RIGHT:XmARROW_LEFT,XmNuserData,i?CAL_NEXT251:CAL_PREV251,NULL);
        ui->nav[i]=nav;
        XtAddCallback(nav,XmNactivateCallback,form_change251,(XtPointer)b);
        if(!i) ui->month=XtVaCreateManagedWidget("month",xmLabelWidgetClass,row,NULL);
    }
    /* One packed grid keeps weekday headings aligned under CDE fonts.
       tools::Date numbers Monday as zero, struct tm numbers Sunday as zero. */
    row=XtVaCreateManagedWidget("weeks",xmRowColumnWidgetClass,panel,
        XmNorientation,XmHORIZONTAL,XmNpacking,XmPACK_COLUMN,XmNnumColumns,7,
        XmNspacing,1,XmNmarginHeight,0,NULL);
    for(i=0;i<7;i++) {
        struct tm day;
        char heading[64];
        Widget title;
        memset(&day,0,sizeof(day));
        day.tm_wday=(i+1)%7;
        if(!strftime(heading,sizeof(heading),"%a",&day)) return NULL;
        title=XtVaCreateManagedWidget("weekday",xmLabelWidgetClass,row,NULL);
        label251(title,heading);
    }
    for(i=0;i<42;i++) {
        ui->days[i]=XtVaCreateManagedWidget("day",xmPushButtonWidgetClass,row,
            XmNdefaultButtonShadowThickness,1,XmNrecomputeSize,False,XmNuserData,i+1,NULL);
        XtInsertEventHandler(ui->days[i],KeyPressMask,False,calendar_key251,(XtPointer)b,XtListHead);
        XtAddCallback(ui->days[i],XmNactivateCallback,form_change251,(XtPointer)b);
    }
    update_calendar251(panel,a);
    return panel;
}
