struct Column251 {
    std::function<Bitmap(const OUString&,int,int,bool)> render;
    OUString title;
    OString caption;
    int width=0,align=0;
    bool visible=true,radio=false;
    TriState indicator=TRISTATE_INDET;
};
struct Columns251 {
    std::vector<Column251> specs;
    std::vector<column251> wire;
    bool headers=true;
    int clicked=-1;
    Column251& at(int i) {
        if(i<0 || i>32766) throw std::out_of_range("Motif tree column");
        if(i>=int(specs.size())) specs.resize(i+1);
        return specs[i];
    }
    void prepare(layout251& layout) {
        wire.resize(specs.size());
        for(size_t i=0;i<specs.size();++i) {
            auto& col=specs[i];
            auto label=col.title;
            if(col.indicator!=TRISTATE_INDET) label+=col.indicator==TRISTATE_TRUE?u" v"_ustr:u" ^"_ustr;
            col.caption=OUStringToOString(label,osl_getThreadTextEncoding());
            wire[i]={headers?col.caption.getStr():"",col.width,col.visible,col.align,0};
        }
        layout.columns=wire.data();layout.ncols=wire.size();
    }
};
