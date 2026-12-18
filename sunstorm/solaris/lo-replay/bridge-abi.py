from pathlib import Path
for name in ['cpp2uno','uno2cpp']:
 p=Path('/src/bridges/source/cpp_uno/gcc3_linux_sparc')/(name+'.cxx')
 s=p.read_text()
 if '#include <alloca.h>' not in s:s=s.replace('#include <sal/config.h>','#include <sal/config.h>\n#include <alloca.h>')
 if name=='cpp2uno' and 'code, sal_PtrDiff writetoexecdiff,' in s:
  s=s.replace('code, sal_PtrDiff writetoexecdiff,','code,\n#ifdef USE_DOUBLE_MMAP\n    sal_PtrDiff writetoexecdiff,\n#endif')
  s=s.replace('    (*slots) -= functionCount;','#ifndef USE_DOUBLE_MMAP\n    constexpr sal_PtrDiff writetoexecdiff = 0;\n#endif\n    (*slots) -= functionCount;')
 p.write_text(s)
# Assembly reads all six incoming registers even when C++ doesn't use them.
p=Path('/src/bridges/source/cpp_uno/gcc3_linux_sparc/uno2cpp.cxx')
p.write_text(p.read_text().replace('__attribute__((noinline))','__attribute__((noipa))'))
s=p.read_text()
if 'reg_count asm' not in s:
 s=s.replace('sal_Int32 /* nVtableIndex */','sal_Int32 nVtableIndex').replace('sal_Int32 * /*pStackLongs*/','sal_Int32 * pStackLongs').replace('sal_Int32 /*nStackLongs*/','sal_Int32 nStackLongs')
 s=s.replace('    volatile long long saveReg[7];','''    volatile long long saveReg[7];
    register void * reg_this asm("i0") = pAdjustedThisPtr;
    register sal_Int32 reg_slot asm("i1") = nVtableIndex;
    register sal_Int32 * reg_args asm("i4") = pStackLongs;
    register sal_Int32 reg_count asm("i5") = nStackLongs;''')
 s=s.replace('"r"(&saveReg[0])','"r"(&saveReg[0]), "r"(reg_this), "r"(reg_slot), "r"(reg_args), "r"(reg_count)').replace('"memory"','"cc", "memory"')
 p.write_text(s)
p=Path('/src/bridges/source/cpp_uno/gcc3_linux_sparc/cpp2uno.cxx')
s=p.read_text()
if 'static void cpp_vtable_call()' in s:
 a=s.index('static void cpp_vtable_call()')
 b=s.index('    const sal_Bool bComplex',a)
 s=s[:a]+'''static __attribute__((noipa,optimize("O2"))) void cpp_vtable_call(
    int nFunctionIndex, void** pCallStack, int vTableOffset)
{
    sal_Int64 nRegReturn = 0;
    void * pRegReturn = &nRegReturn;
'''+s[b:]
 p.write_text(s)
p.write_text(p.read_text().replace('noipa,optimize("O0")','noipa,optimize("O2")'))
