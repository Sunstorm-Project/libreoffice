from pathlib import Path
s=Path('both.sh').read_text().replace('"$p/soffice.bin" "-env:', 'export SST_TRACE_DIR=$PWD/$out\n"$p/live$1" "-env:')
s=s.replace('for phase in blank type scroll save;do','j=0\nfor phase in blank type scroll save again third;do\n j=$((j+1))')
s=s.replace(' if [ "$phase" != blank ]; then "$out/keys" "$phase" || exit 4;fi',''' case "$phase" in
  blank) ;;
  again|third) "$out/keys" edit || exit 4; sleep 12; "$out/keys" save || exit 4 ;;
  *) "$out/keys" "$phase" || exit 4 ;;
 esac''')
s=s.replace(' "$out/map" "$app"', ''' touch "$out/ask$j"
 k=0
 until [ -f "$out/done$j" ]; do
  sleep 2
  k=$((k+1))
  [ "$k" -lt 40 ] || { tail "$out/log";exit 10; }
 done
 head -1 "$out/result$j"
 case "$phase" in save|again|third) cp "$out/blank.odt" "$out/$phase.odt" ;; esac
 "$out/map" "$app"''')
Path('live.sh').write_text(s)
s=Path('both.py').read_text().replace('both.sh','live.sh').replace('("short" if','("repeat" if').replace(" for f in ['keys'",''' h.upload(str(base/'live'),d+'/libreoffice/program/live'+n,mode=0o700)
 for f in ['keys' ''').replace('timeout=3300','timeout=4800').replace("   pass","""   file='result'+str(['blank','type','scroll','save','again','third'].index(name)+1)
   h.download(out+'/'+file,root/file)
   print((root/file).read_text().splitlines()[0],flush=True)""")
s=s[:s.index(" for name in ['blank.odt'")]+''' for name in ['log','timeline','save.odt','again.odt','third.odt']+['result'+str(i) for i in range(1,7)]:
  if not (root/name).exists():
   try:h.download(out+'/'+name,root/name)
   except Exception as e:print(name,e,flush=True)
finally:h.close()
'''
Path('live.py').write_text(s)
