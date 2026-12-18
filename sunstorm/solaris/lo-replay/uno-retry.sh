set -eu
f=/src/cppuhelper/source/tdmgr.cxx
grep -q '<alloca.h>' "$f" || sed -i '/#include <sal\/config.h>/a #include <alloca.h>' "$f"
bash /out/make.sh -k Library_salhelper Library_cppu Library_gcc3_uno Library_cppuhelper
