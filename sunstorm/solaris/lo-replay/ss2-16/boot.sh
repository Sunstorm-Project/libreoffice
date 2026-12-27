#!/bin/bash
set -eu
umask 077
case ${SS2_TEST_RAM:-16} in
  16) ram=16; role=qualification ;;
  32|48) ram=$SS2_TEST_RAM; role=memory-development ;;
  64) ram=64; role=ui-development ;;
  *) echo 'SS2_TEST_RAM must be 16, 32, 48 or 64 (complete SS2 banks)' >&2; exit 2 ;;
esac
profile=
if [[ -n ${SS2_TEXT_PACKAGE:-} || -n ${SS2_TEXT_PROOF:-} || -n ${SS2_TEXT_PLUGIN:-} ]]; then
    if [[ $ram != 64 || ${SS2_DISK_CAP:-0} != 4 || -z ${SS2_UFS_BASE:-} ||
          ${SS2_TEXT_PACKAGE:-} != /* || ${SS2_TEXT_PROOF:-} != /* || ${SS2_TEXT_PLUGIN:-} != /* ]]; then
        echo 'Text profiling needs the capped 64 MiB UFS guest and absolute package, proof and plugin paths.' >&2
        exit 2
    fi
    profile=$(cd "$(dirname "$0")" && pwd)/text-profile251.py
fi
# Count allocated blocks, including the unpacked copies beside the ISOs.
# Never prune here. A stopped guest may still be another run's backing disk.
(
    cd /private/tmp
    shopt -s nullglob
    disks=(lo-ss2.*/root.qcow2)
    media=(lo-office251.??????{,.iso} lo-weld[0-9][0-9].??????{,.iso} lo-weld[0-9][0-9][0-9].??????{,.iso} lo-warn.??????{,.iso} lo-ufs*.??????)
    used=0
    if (( ${#disks[@]} + ${#media[@]} )); then
        set -o pipefail
        # macOS Bash 3.2 treats an empty array as unset under nounset.
        used=$(du -sk ${disks[@]+"${disks[@]}"} ${media[@]+"${media[@]}"} | awk '{sum+=$1} END {print sum+0}')
    fi
    free=$(df -Pk . | awk 'END {print $4}')
    echo "LibreOffice SS2 scratch: ${#disks[@]} disks, ${#media[@]} media/stages, $((used/1024)) MiB allocated, $((free/1024)) MiB free" >&2
    if (( used >= 8*1024*1024 )); then
        echo 'Review finished test disks and staging copies before the next run.' >&2
    fi
)
lab=$(cd "../../../work/ss2-lab" && pwd)
vm=$(mktemp -d /private/tmp/lo-ss2.XXXXXX)
echo "$vm"
cd "$vm"
export SS2_ROM="$lab/ss2-29.rom" QEMU_SPARC="$lab/qemu-system-sparc-ss2" QEMU_NVRAM_FILE="$vm/private.nv" SS2_DISK="$vm/root.qcow2" SS2_AUDIO=none SS2_DISPLAY=none SS2_SERIAL=unix:tty,server=on,wait=off,logfile=serial.log QEMU_SS2_GX_FCODE="$lab/sbus-gx.fc"
cp "$lab/seed-check.bin" "$QEMU_NVRAM_FILE"
base="$lab/${BASE:-cde-installed.qcow2}"
if test -n "${SS2_UFS_BASE:-}"; then
    test -z "${SS2_ISO:-}"
    case "$SS2_UFS_BASE" in /private/tmp/lo-ss2.*/root.qcow2) ;; *) exit 2;; esac
    test -r "$SS2_UFS_BASE"
    base="$SS2_UFS_BASE"
fi
if [[ -n $profile ]]; then
    plugin=$(python3 -IB "$profile" "$SS2_TEXT_PACKAGE" "$SS2_TEXT_PROOF" "$base" "$SS2_TEXT_PLUGIN")
fi
qemu-img create -q -f qcow2 -F qcow2 -b "$base" "$SS2_DISK"
sed "s/-m 64M/-m ${ram}M/" "$lab/qemu-ss2/local-dev/ss2.sh" > private.sh
grep -q -- "-m ${ram}M " private.sh
printf 'ram_MiB=%s\nrole=%s\n' "$ram" "$role" >test-mode.txt
if [[ ${SS2_DISK_CAP:-0} == 4 ]]; then
    test -n "${SS2_UFS_BASE:-}" && test -z "${SS2_ISO:-}" || exit 2
    sed 's/id=hd,file=\$SS2_DISK,format=qcow2"/id=hd,file=$SS2_DISK,format=qcow2,bps=4194304"/' private.sh > limited.sh
    grep -q 'id=hd,.*bps=4194304"' limited.sh
    mv limited.sh private.sh
    echo 'disk_bytes_per_second=4194304' >>test-mode.txt
elif [[ ${SS2_DISK_CAP:-0} != 0 ]]; then exit 2
fi
set -- -monitor unix:monitor,server=on,wait=off -nic user,id=ssnet,model=lance,restrict=on,mac=02:00:20:12:34:66
if [[ -n $profile ]]; then
    echo 'instrumentation=executed251' >>test-mode.txt
    set -- -plugin "$plugin" "$@"
fi
if [[ ${SS2_READ_TRACE:-0} == 1 ]]; then
    set -- -trace enable=blk_co_preadv,file="$vm/reads.trace" "$@"
fi
exec bash private.sh "$@"
