"""Apply to the disposable target staging tree only. Native build tools retain their own services."""
from pathlib import Path
import sys
import re

src = Path(sys.argv[1])

def edit(name,pattern,replacement,count=1):
 p=src/name
 s=p.read_text()
 t,n=re.subn(pattern,lambda m: replacement(m) if callable(replacement) else replacement,s,flags=re.M)
 assert n==count,(name,n)
 p.write_text(t)
# Keep the build-host graph intact.
edit('RepositoryModule_host.mk',r'^[ \t]*(binaryurp|remotebridges) \\\n', '',2)
edit('desktop/Module_desktop.mk',r'^ +Library_offacc \\\n','')
edit('solenv/gbuild/Conditions.mk',r'^define gb_CondExeUno\n\$\(if \$\(and ', 'define gb_CondExeUno\n$(if $(and $(filter-out SOLARIS,$(OS)),')
edit('Repository.mk',r'^\t(binaryurp|offacc|uuresolver) ',lambda m:'\t$(if $(filter-out SOLARIS,$(OS)),'+m[1]+') ',3)
io=(src/'io/source/io.component').read_text()
io,n=re.subn(r'  <implementation name="com.sun.star.comp.io.(?:Acceptor|Connector)"[\s\S]*?</implementation>\n','',io)
assert n==2
(src/'io/source/localio.component').write_text(io)
edit('io/Library_io.mk','io/source/io,ure/services','io/source/$(if $(filter SOLARIS,$(OS)),localio,io),ure/services')
edit('io/Library_io.mk',r'^    io/source/(acceptor|connector)/([^ ]+) \\$',lambda m:'    $(if $(filter-out SOLARIS,$(OS)),'+m[0].strip().split()[0]+') \\',6)
edit('desktop/source/app/appinit.cxx',r'    // read accept string from configuration[\s\S]*?    configureUcb\(\);','    configureUcb();')
edit('desktop/source/app/appinit.cxx',r'void Desktop::createAcceptor\([^\n]+\n\{[\s\S]*?^\}', 'void Desktop::createAcceptor(const OUString&)\n{\n    // External UNO automation is unavailable in the Sunstorm desktop.\n}')
edit('desktop/source/app/cmdlineargs.cxx',r'                m_(un)?accept.push_back\(rest\);','                m_unknown = "External UNO automation is unavailable";',2)
edit('desktop/source/app/cmdlinehelp.cxx',r'^ *"   --accept=[\s\S]*?^ *".*--unaccept=all.*$','')
