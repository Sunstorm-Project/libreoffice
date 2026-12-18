from pathlib import Path
import tarfile, re, gzip, hashlib, xml.etree.ElementTree as ET
names={'main':['TableWizard'],'impress':['PresenterScreen','Effects']}
setup=[]
with tarfile.open('../desktop.tar.gz') as t:
 for stem,targets in names.items():
  filename=stem+'.xcd'
  raw=t.extractfile('libreoffice/share/registry/'+filename).read()
  reduced=raw
  for name in targets:
   pattern=rb'<oor:component-data [^>]*oor:name="'+name.encode()+rb'"[^>]*>.*?</oor:component-data>'
   reduced,n=re.subn(pattern,b'',reduced,flags=re.S)
   assert n==1
  original=ET.fromstring(raw)
  key='{http://openoffice.org/2001/registry}name'
  kept=[e for e in original if not(e.tag.endswith('}component-data') and e.get(key) in targets)]
  assert list(map(ET.tostring,kept))==list(map(ET.tostring,ET.fromstring(reduced)))
  print(stem,len(raw),len(reduced))
  Path(filename+'.gz').write_bytes(gzip.compress(reduced,mtime=0))
  setup.extend([f'echo "{hashlib.sha256(raw).hexdigest()}  $p/../share/registry/{filename}" | sha256sum -c - || exit 8',
                f'gzip -dc "$out/{filename}.gz" > "$out/reg/{filename}" || exit 8',
                f'echo "{hashlib.sha256(reduced).hexdigest()}  $out/reg/{filename}" | sha256sum -c - || exit 8'])
setup.insert(0,'cp -R "$p/../share/registry" "$out/reg" || exit 8')
setup.append(r"""layers=$(sed -n 's/^CONFIGURATION_LAYERS=//p' "$p/fundamentalrc" | sed "s@[$][{]BRAND_BASE_DIR[}]/share/registry@file://$PWD/$out/reg@g")
case "$layers" in xcsxcu:file://*/reg*) ;; *) exit 8 ;; esac""")
s=Path('stream.sh').read_text().replace('export SST_TRACE_DIR','\n'.join(setup)+'\nexport SST_TRACE_DIR').replace('"-env:UserInstallation=', '"-env:CONFIGURATION_LAYERS=$layers" "-env:UserInstallation=')
Path('registry.sh').write_text(s)
Path('registry.py').write_text(Path('stream.py').read_text().replace('stream.sh','registry.sh').replace("'stream.gz']","'stream.gz','main.xcd.gz','impress.xcd.gz']").replace("['log','timeline'", "['profile/user/registrymodifications.xcu','log','timeline'").replace('root.mkdir()',"""root.mkdir()
(root/'profile/user').mkdir(parents=True)"""))
