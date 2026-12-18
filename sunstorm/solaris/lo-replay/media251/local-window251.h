enum localop251 {LOCALREAD251,LOCALSIZE251,LOCALSHOW251,LOCALENABLE251,LOCALFOCUS251,LOCALDROP251,LOCALLISTEN251};
enum localnotify251 {LOCALWINDOW251=1,LOCALFOCUSEVENT251,LOCALKEY251,LOCALMOUSE251,LOCALMOTION251,LOCALPAINT251};
struct localwindow251 {
    struct localwindow251 *next;
    void *owner,*widget,*connection;
    unsigned long xid;
    int child,visible,enabled,focus,x,y,width,height,flags,listeners,disposed;
    int (*call)(struct localwindow251 *,int);
    void (*notify)(void *,int,int,int,int,int,int,int);
};
