// Keep indexed pixels through the OutputDevice boundary. Adjacent strips
// share the same rounded edge even when the destination is scaled.
struct Snapshot251 {
    OutputDevice& output;
    Point origin;
    Size size;
    static int paint(void* context,int width,int height,int y,int rows,
                     const unsigned char* rgb,const unsigned char* data,int stride) {
        try {
            auto& s=*static_cast<Snapshot251*>(context);
            auto edge=[&](int row) {
                return s.output.PixelToLogic(Size(s.size.Width(),
                    tools::Long((sal_Int64(row)*s.size.Height()+height/2)/height)));
            };
            auto start=edge(y),end=edge(y+rows);
            if(end.Height()==start.Height()) return 1;
            BitmapPalette palette(256);
            for(int i=0;i<256;++i)
                palette[i]=BitmapColor(rgb[3*i],rgb[3*i+1],rgb[3*i+2]);
            Bitmap tile(Size(width,rows),vcl::PixelFormat::N8_BPP,&palette);
            {
                BitmapScopedWriteAccess pixels(tile);
                if(!pixels || !pixels->HasPalette()) return 0;
                for(int j=0;j<rows;++j)
                    for(int i=0;i<width;++i)
                        pixels->SetPixelIndex(j,i,data[j*stride+i]);
            }
            s.output.DrawBitmap(Point(s.origin.X(),s.origin.Y()+start.Height()),
                Size(end.Width(),end.Height()-start.Height()),tile);
            return 1;
        } catch(...) {return 0;}
    }
};
