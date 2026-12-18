from pathlib import Path
p=Path('/src/external/icu/ExternalProject_icu.mk')
s=p.read_text()
if 'icu-data.sh' not in s:
 a='&& $(MAKE) $(if $(CROSS_COMPILING),DATASUBDIR=data) $(if $(verbose),VERBOSE=1)'
 assert s.count(a)==2
 i=s.rindex(a)
 assert "MACOSX" in s[i:i+160]
 p.write_text(s[:i]+s[i:].replace(a,a+' $(if $(filter SOLARIS,$(OS)),&& bash /out/icu-data.sh)'))
