/* The document backend computes civil dates. Motif owns navigation and selection. */
int sst251_calendar_v1(void) { return 1; }
struct calendar_ui251 {
    Widget month,days[42];
};
static void update_calendar251(Widget panel,struct item251 *a) {
    struct calendar_ui251 *ui=NULL;
    const struct calendar251 *cal=(const struct calendar251 *)a->text;
    int i;
    char text[32];
    XtVaGetValues(panel,XmNuserData,&ui,NULL);
    sprintf(text,"%04d-%02d",cal->year,cal->month);
    label251(ui->month,text);
    for(i=0;i<42;i++) {
        int day=i+1-cal->offset;
        Boolean valid=day>0 && day<=cal->count;
        if(valid) sprintf(text,"%2d",day); else strcpy(text,"  ");
        label251(ui->days[i],text);
        XtSetSensitive(ui->days[i],valid);
        XtVaSetValues(ui->days[i],XmNshowAsDefault,valid && day==cal->day?1:0,NULL);
    }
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
            XmNarrowDirection,i?XmARROW_RIGHT:XmARROW_LEFT,XmNuserData,i?44:43,NULL);
        XtAddCallback(nav,XmNactivateCallback,form_change251,(XtPointer)b);
        if(!i) ui->month=XtVaCreateManagedWidget("month",xmLabelWidgetClass,row,NULL);
    }
    for(i=0;i<42;i++) {
        if(i%7==0) row=XtVaCreateManagedWidget("week",xmRowColumnWidgetClass,panel,
            XmNorientation,XmHORIZONTAL,XmNspacing,1,XmNmarginHeight,0,NULL);
        ui->days[i]=XtVaCreateManagedWidget("day",xmPushButtonWidgetClass,row,
            XmNdefaultButtonShadowThickness,1,XmNrecomputeSize,False,XmNuserData,i+1,NULL);
        XtAddCallback(ui->days[i],XmNactivateCallback,form_change251,(XtPointer)b);
    }
    update_calendar251(panel,a);
    return panel;
}
