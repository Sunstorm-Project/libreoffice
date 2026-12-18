from pathlib import Path
base = Path('/src/sd/source/ui/view')
objects = Path('pages251.list').read_text()
for name, anchor, trace in [
    ('viewshe2','    GetActiveWindow()->SetVisibleXY(fX, fY);',
     r'    fprintf(stderr,"DRAW251 request %ld %ld frac %g %g active %p content %p\n",long(nScrollX),long(nScrollY),fX,fY,(void*)GetActiveWindow(),(void*)mpContentWindow.get());'),
    ('sdwindow','    Scroll(nOldX - maWinPos.X(), nOldY - maWinPos.Y(), ScrollFlags::Children);',
     r'    fprintf(stderr,"DRAW251 window %p dy %ld old %ld new %ld height %ld view %ld\n",(void*)this,long(nOldY-maWinPos.Y()),long(nOldY),long(maWinPos.Y()),long(GetOutputSizePixel().Height()),long(maViewSize.Height()));')]:
    src=(base/(name+'.cxx')).read_text()
    if name == 'viewshe2':
        src = Path('viewshe2251.cxx').read_text()
    assert src.count(anchor)==1,(name,src.count(anchor))
    Path(name+'251.cxx').write_text('#include <cstdio>\n'+src.replace(anchor,trace+'\n'+anchor))
    old='/tmp/check/workdir/CxxObject/sd/source/ui/view/'+name+'.o'
    if name == 'viewshe2':
        continue
    assert objects.count(old)==1
    objects=objects.replace(old,'/out/media251/'+name+'251.o')
Path('pages251.list').write_text(objects)
