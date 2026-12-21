#!/bin/bash
# Compare compiler-emitted object sizes in the two SPARC configuration trees.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
test "$#" == 2
source <(head -8 "$recipes/native-ui251.sh")
probe=$(mktemp -d)
trap 'rm -f "$probe"/{control,trial}.o; rmdir "$probe"' EXIT
for mode in control trial;do
    src="$1/configmgr/source"
    test "$mode" == control || src="$2/configmgr/source"
    sparc-sun-solaris2.7-g++ -I"$src" -I"$t/boost" "${flags[@]}" -UVCL_DLLIMPLEMENTATION \
        -I/src/configmgr/inc -I/src/configmgr/source -c -x c++ -o "$probe/$mode.o" - <<'END'
#include "nodemap.hxx"
#include "groupnode.hxx"
#include "setnode.hxx"
#include "propertynode.hxx"
using namespace configmgr;
extern "C" {
char wrapper[sizeof(NodeMap)];
char group_object[sizeof(GroupNode)];
char set_object[sizeof(SetNode)];
char property_object[sizeof(PropertyNode)];
char cursor[sizeof(NodeMap::iterator)];
char payload[sizeof(NodeMapImpl::value_type)];
char ptr[sizeof(NodeMapImpl::value_type*)];
#ifdef BOOST_CONTAINER_MAP_HPP
char ordered_entry[sizeof(NodeMapImpl::stored_allocator_type::value_type)];
#endif
}
END
    sparc-sun-solaris2.7-nm -S --radix=d "$probe/$mode.o" | awk -v mode="$mode" '$3=="B"{print mode,$4,$2+0}'
done
