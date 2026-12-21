#!/bin/ksh
# Run explicitly on the installed SS2, with the test UFS tree mounted at /mnt.
set -eu
umask 022
export LD_LIBRARY_PATH=/mnt/libreoffice/program
export FONTCONFIG_FILE=/mnt/fonts.conf FONTCONFIG_PATH=/mnt
case ${1:-} in
    install)
        mkdir /var/lo37-fc
        /mnt/font-cache251 build
        ;;
    update)
        test -d /var/lo37-fc && test ! -L /var/lo37-fc || exit 2
        /mnt/font-cache251 build
        ;;
    verify) ;;
    *) exit 2 ;;
esac
# Require a fresh Fontconfig process with no in-memory cache references.
exec /mnt/font-cache251 verify
