struct Surface251 {
    canvas251 callbacks{};
    FactoryFunction testFactory;
    void* testController=nullptr;
    OUString name;
    Bitmap bitmap;
    std::unique_ptr<BitmapScopedReadAccess> access;
    bool fit=false,mirror=false;
    Point offset;
    Size pixels;
    std::function<void(int,int,int,int,int,int)> draw;
    std::function<int(int,int,int,int,int)> mouse;
    Surface251() {
        callbacks.data=this;
        callbacks.begin=[](void* opaque,int w,int h,int x,int y,int dx,int dy)->int {
            auto& s=*static_cast<Surface251*>(opaque);
            try {
                if(s.draw) s.draw(w,h,x,y,dx,dy);
                if(s.bitmap.IsEmpty()) return 0;
                s.pixels=s.bitmap.GetSizePixel();
                s.access=std::make_unique<BitmapScopedReadAccess>(s.bitmap);
                if(!*s.access) {s.access.reset();return 0;}
                return 1;
            } catch(...) {s.access.reset();return 0;}
        };
        callbacks.pixel=[](void* opaque,int x,int y)->unsigned long {
            auto& s=*static_cast<Surface251*>(opaque);
            x-=s.offset.X();y-=s.offset.Y();
            if(s.fit) {
                x=x*s.pixels.Width()/s.callbacks.width;
                y=y*s.pixels.Height()/s.callbacks.height;
                if(s.mirror) x=s.pixels.Width()-1-x;
            }
            if(x<0 || y<0 || x>=s.pixels.Width() || y>=s.pixels.Height()) return 0;
            auto c=(*s.access)->GetColor(y,x);
            return (static_cast<unsigned long>(c.GetAlpha())<<24)|(c.GetRed()<<16)|(c.GetGreen()<<8)|c.GetBlue();
        };
        callbacks.end=[](void* opaque){
            auto& s=*static_cast<Surface251*>(opaque);
            s.access.reset();
            if(s.draw) s.bitmap=Bitmap();
        };
    }
    void invalidate(int x=0,int y=0,int w=0,int h=0) {
        if(callbacks.widget && callbacks.refresh) callbacks.refresh(callbacks.widget,x,y,w,h);
    }
    void update(Bitmap b) {
        name.clear();bitmap=std::move(b);invalidate();
    }
    bool prepare(const layout251& layout) {
        if(!name.isEmpty()) {
            bitmap=::Image(StockImage::Yes,name).GetBitmap();
            if(bitmap.IsEmpty()) return false;
        }
        Size size=bitmap.GetSizePixel();
        callbacks.width=layout.width>0?layout.width:draw?160:std::max<tools::Long>(1,size.Width());
        callbacks.height=layout.height>0?layout.height:draw?96:std::max<tools::Long>(1,size.Height());
        if(mouse) callbacks.input=[](void* opaque,int kind,int x,int y,int button,int state)->int {
            auto& s=*static_cast<Surface251*>(opaque);
            try {return s.mouse?s.mouse(kind,x,y,button,state):0;} catch(...) {return 0;}
        };
        return callbacks.width<=4096 && callbacks.height<=4096;
    }
};
