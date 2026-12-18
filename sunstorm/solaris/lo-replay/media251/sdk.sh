#!/bin/bash
set -euo pipefail
iso=../../../work/ss2-lab/release-251/sun-solaris-2.5.1-install-sparc.iso
stage=$(mktemp -d /private/tmp/lo-sdk.XXXXXX)
tar xf "$iso" -C "$stage" Solaris_2.5.1/SUNWhea/reloc.cpio.Z Solaris_2.5.1/SUNWxwinc/reloc.cpio.Z Solaris_2.5.1/SUNWarc/reloc.cpio.Z 'export/exec/sparc.Solaris_2.5.1/lib/*.so*' 'export/exec/sparc.Solaris_2.5.1/openwin/lib/*.so*'
mkdir "$stage/root"
tar xf "$stage/Solaris_2.5.1/SUNWhea/reloc.cpio.Z" -C "$stage/root"
tar xf "$stage/Solaris_2.5.1/SUNWarc/reloc.cpio.Z" -C "$stage/root" 'usr/ccs/lib/*.o'
tar xf "$stage/Solaris_2.5.1/SUNWxwinc/reloc.cpio.Z" -C "$stage/root/usr"
mv "$stage/export/exec/sparc.Solaris_2.5.1/lib" "$stage/root/usr/"
mv "$stage/export/exec/sparc.Solaris_2.5.1/openwin/lib" "$stage/root/usr/openwin/"
COPYFILE_DISABLE=1 tar --no-xattrs -czf sdk251.tar.gz -C "$stage/root" usr
echo "$stage"
