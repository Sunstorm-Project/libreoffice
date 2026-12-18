from pathlib import Path
p=Path('/src/i18npool/CustomTarget_breakiterator.mk')
s=p.read_text()
if 'break-data.py' not in s:
 a='cat $(subst _dat,_tmp,$@) >> $@)'
 b='$(call gb_ExternalExecutable_get_command,genccode) -n OpenOffice'
 c='$(i18npool_BIDIR)/%_brk.c : $(i18npool_BIDIR)/%.brk'
 assert all(s.count(t)==1 for t in (a,b,c))
 s=s.replace(a,a[:-1]+' $(if $(filter SOLARIS,$(OS)),&& python3 /out/break-data.py index $@))')
 s=s.replace(b,'$(if $(filter SOLARIS,$(OS)),python3 /out/break-data.py rule $< && )'+b)
 s=s.replace(c,c+' $(SRCDIR)/i18npool/CustomTarget_breakiterator.mk')
 p.write_text(s)
