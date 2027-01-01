# SPDX-License-Identifier: MPL-2.0
# Private regression media only. Avoid typing long shell programs through
# the emulated keyboard. Mutations run once, with a fresh serial receipt.
umask 077
case "$1" in
    terminal|pointer|mount|office)
        [ "$#" = 2 ] || exit 2
        case "$2" in lo?????????) ;; *) exit 2 ;; esac
        case "$2" in *[!a-z0-9]*) exit 2 ;; esac
        setup() {
            case "$1" in
                terminal) /bin/true ;;
                pointer) /usr/openwin/bin/xset m 1 1 ;;
                mount) /usr/sbin/mount -F lofs -o ro /export/home/lo37 /mnt ;;
                office) test -x /mnt/libreoffice/program/soffice.bin ;;
            esac
        }
        exec 3>/dev/cua/a || exit 1
        if setup "$1" 2>&3; then
            echo "$2ok" >&3
        else
            echo "$2err" >&3
            exit 1
        fi
        exit 0 ;;
esac
[ "$#" = 5 ] || exit 2
case "$1" in
    clip|cliplive) [ "$3" = odt ] && [ "$4" = saved ] || exit 2 ;;
    large) [ "$3" = odt ] && [ "$4" = saved ] || exit 2 ;;
    new|again|menu|chooser|catalog) ;;
    *) exit 2 ;;
esac
case "$2" in ????????) ;; *) exit 2 ;; esac
case "$2" in *[!0-9a-f]*) exit 2 ;; esac
case "$3" in odt|ods|odg) ;; *) exit 2 ;; esac
case "$4" in saved|prepared|returned|discard|save) ;; *) exit 2 ;; esac
case "$5" in ????????) ;; *) exit 2 ;; esac
case "$5" in *[!0-9a-f]*) exit 2 ;; esac
dir=/var/tmp/ss$2
p=$dir/sample.$3
run_document() {
    if [ "$1" = chooser ]; then
        case "$4" in
            saved) mkdir "$dir" || return $? ;;
            returned) test -d "$dir" && test ! -L "$dir" &&
                      test -s "$p" && test ! -L "$p" || return 1 ;;
            *) return 2 ;;
        esac
        case "$3" in odt) app=writer ;; ods) app=calc ;; odg) app=draw ;; esac
        # Both launches are deliberately untitled. Only the UI supplies
        # the filename. Do not launch an existing document by argument.
        echo "opening$5" >/dev/cua/a || return $?
        /bin/ksh /mnt/office-run.sh "$app" || return $?
        test -f "$p" && test -s "$p" && test ! -L "$p" || return 1
        uuencode "$p" "$4" >/dev/cua/a
        return $?
    fi
    if [ "$1" != again ]; then
        fixture=/mnt/blank.$3
        if [ "$1" = large ]; then fixture=/mnt/tdf120731.odt; fi
        mkdir "$dir" && cp "$fixture" "$p" && chmod 600 "$p" || return $?
    fi
    test -d "$dir" && test ! -L "$dir" && test -f "$p" && test -s "$p" && test ! -L "$p" || return 1
    echo "opening$5" >/dev/cua/a || return $?
    if [ "$1" = cliplive ]; then
        # Preserve numeric events even when a failed clipboard assertion
        # prevents a normal close. Never send application stderr to serial.
        exec 4>/dev/cua/a || return 1
        echo "clip-start-$5" >&4 || return $?
        SST251_CLIP_TRACE=1 SST251_CLIP_LIVE=1 /bin/ksh /mnt/office-run.sh reopen "$p" || return $?
        echo "clip-end-$5" >&4 || return $?
        uuencode "$p" "$4" >&4
        return $?
    fi
    if [ "$1" = catalog ] || [ "$1" = clip ]; then
        # Fresh blank fixture only. Collect the launcher's own numeric
        # records after it exits, never the rest of its stderr.
        [ "$4" = saved ] || return 2
        if [ "$1" = clip ]; then
            prefix=clip251
            SST251_CLIP_TRACE=1 /bin/ksh /mnt/office-run.sh reopen "$p" &
        else
            prefix=control251
            SST251_CONTROL_TRACE=1 /bin/ksh /mnt/office-run.sh reopen "$p" &
        fi
        launcher=$!
        wait "$launcher" || return $?
        log=/var/tmp/lo251.$launcher/log
        test -f "$log" && test ! -L "$log" || return 1
        {
            echo "$1-start-$5" || return $?
            grep "^$prefix " "$log" || return $?
            echo "$1-end-$5" || return $?
            uuencode "$p" "$4"
        } >/dev/cua/a
        return $?
    fi
    if [ "$1" = menu ]; then
        SST251_MENU_FD=4 /bin/ksh /mnt/office-run.sh reopen "$p" 4>/dev/cua/a
    else
        /bin/ksh /mnt/office-run.sh reopen "$p"
    fi && uuencode "$p" "$4" >/dev/cua/a
}
run_document "$@" || {
    rc=$?
    echo "document-failed $rc" >/dev/cua/a
    exit "$rc"
}
