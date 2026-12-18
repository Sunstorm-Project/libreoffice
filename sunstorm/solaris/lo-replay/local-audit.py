from pathlib import Path
import re,subprocess,sys
base=(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/check/instdir'))/'program'
checks=[base/'libiolo.so',base/'services.rdb',base/'services/services.rdb']
failed=[]
for p in base.rglob('*'):
 if re.fullmatch(r'lib(?:binaryurp|uuresolver|offacc)(?:lo)?\.so(?:\..*)?|uno(?:\.bin)?',p.name):
  failed.append(str(p))
 if p.name.endswith('.rdb') and p.is_file():
  blob=p.read_bytes()
  for service in (b'com.sun.star.connection.Acceptor',b'com.sun.star.connection.Connector',b'com.sun.star.office.Acceptor',b'com.sun.star.bridge.UnoUrlResolver',b'com.sun.star.bridge.BridgeFactory'):
   if service in blob:failed.append(str(p)+' '+service.decode())
for p in checks:
 if not p.is_file():failed.append('missing '+str(p))
if checks[0].exists():
 data=subprocess.check_output(['sparc-sun-solaris2.7-nm','-D',str(checks[0])],text=True)
 if re.search('io_O(Acceptor|Connector)_get_implementation',data):failed.append('transport constructor still exported')
 if 'io_OTextInputStream_get_implementation' not in data:failed.append('missing text input stream')
print('\n'.join(failed) if failed else 'Local UNO package audit passed')
sys.exit(bool(failed))
