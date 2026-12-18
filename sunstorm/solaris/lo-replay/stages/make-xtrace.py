from pathlib import Path
s=Path('live.cxx').read_text().replace('static void* watch',Path('xtrace.cxx').read_text()+'\nstatic void* watch').replace('int fd=open(path','phase=j+1; int fd=open(path')
Path('xmain.cxx').write_text(s)
Path('build-x.sh').write_text(Path('build-live.sh').read_text().replace('/out/stages/live.cxx','-fpermissive -isystem /opt/sysroot-build/usr/openwin/include /out/stages/xmain.cxx').replace('-o /out/stages/live','-o /out/stages/xmain'))
s=Path('registry.py').read_text().replace("base/'live'","base/'xmain'").replace("   file='result'", """   if name in ('blank','type','scroll','third'):
    try:h.channel('screen').sock.settimeout(45);print(h.snapshot(root/(name+'.png')),flush=True)
    except Exception as e:print('snapshot error',e,flush=True)
   file='result'""")
Path('xrun.py').write_text(s)
