#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
dir=/tmp/desktop251-local/config-pool
mkdir -p "$dir"
cp /src/configmgr/source/*.{hxx,cxx} "$dir/"
cat > "$dir/pool251.hxx" <<'CPP'
#pragma once
#include <memory_resource>
#include <cstdlib>
namespace configmgr {
inline std::pmr::memory_resource* storage251() {
    static auto *resource = std::getenv("SST251_POOL")
        ? static_cast<std::pmr::memory_resource*>(new std::pmr::synchronized_pool_resource)
        : std::pmr::new_delete_resource();
    return resource;
}
}
CPP
python3 - "$dir" <<'PY'
from pathlib import Path
import sys
for name,old,new in [
('node','class Node: public salhelper::SimpleReferenceObject {\npublic:', '''class Node: public salhelper::SimpleReferenceObject {
public:
    static void* operator new(std::size_t n) { return storage251()->allocate(n); }
    static void operator delete(void* p, std::size_t n) noexcept { storage251()->deallocate(p,n); }'''),
('config_map','public std::map<OUString, T, LengthContentsCompare>\n{','''public std::pmr::map<OUString, T, LengthContentsCompare>
{
    config_map(): std::pmr::map<OUString,T,LengthContentsCompare>(configmgr::storage251()) {}''')]:
    p=Path(sys.argv[1])/(name+'.hxx')
    s=p.read_text()
    assert s.count(old)==1,name
    p.write_text('#include "pool251.hxx"\n'+s.replace(old,new))
PY
flags+=(-UVCL_DLLIMPLEMENTATION -I/src/configmgr/inc -I/src/configmgr/source)
printf '%s\n' $(cat "$w/LinkTarget/Library/libconfigmgrlo.so.objectlist") | sed "s|.*/|$dir/|" > "$dir/objects"
printf '%q ' sparc-sun-solaris2.7-g++ "${flags[@]}" -c > "$dir/compile"
echo '"${1%.o}.cxx" -o "$1"' >> "$dir/compile"
xargs -P 3 -n 1 bash "$dir/compile" < "$dir/objects"
tr '\n' ' ' < "$dir/objects" > config-pool251.list
CONFIG_POOL251=1 SERVICE_ADVICE251=1 python3 module-advice251.py
