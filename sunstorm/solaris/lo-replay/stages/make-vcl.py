from pathlib import Path
s=Path('stream-build.sh').read_text().replace('comphelper/source/streaming/memorystream','vcl/unx/generic/gdi/cairotextrender').replace('libcomphelper.so','libvcllo.so').replace('Library_comphelper','Library_vcl').replace('stream.gz','vcl8.gz')
s=s[:s.index("sed '")]+"""python3 /out/stages/vcl8.py "$s"
diff -u "$d/source" "$s" > /out/stages/vcl8.diff || test $? -eq 1
"""+s[s.index('bash /out/make.sh'):]
Path('vcl-build.sh').write_text(s)
