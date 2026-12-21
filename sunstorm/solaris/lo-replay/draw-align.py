from pathlib import Path
import sys

src = Path(sys.argv[1])

p=src / 'svx/Library_svxcore.mk'
s=p.read_text()
a='    svx/source/unodraw/unopage '+chr(92)+'\n'
if a in s:
 assert s.count(a)==1
 s=s.replace(a,'')
 s+='''
# On V7 this base subobject may start four bytes into SdMasterPage.
# Store its vtable pointers separately to avoid an unaligned std.
$(eval $(call gb_Library_add_exception_objects,svxcore,svx/source/unodraw/unopage,-fno-store-merging -fno-peephole2))
'''
 p.write_text(s)
