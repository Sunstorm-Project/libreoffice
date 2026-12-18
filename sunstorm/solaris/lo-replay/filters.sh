umask 077
ulimit -c 0
export HOME=$PWD TMPDIR=$PWD PATH=/usr/bin:/usr/sbin:/opt/sst/bin:/usr/openwin/bin LC_ALL=C
unset DISPLAY LD_LIBRARY_PATH FONTCONFIG_FILE FONTCONFIG_PATH
set -e
mkdir roundtrip
office() {
 "$PWD/libreoffice/program/soffice" "-env:UserInstallation=file://$PWD/profile" --headless --norestore --convert-to "$1" --outdir "$PWD/roundtrip" "$PWD/$2"
 test -s "$PWD/roundtrip/$3"
}
office "docx:Office Open XML Text" saved/sun.odt sun.docx
office "xlsx:Calc MS Excel 2007 XML" saved/sun.ods sun.xlsx
cp roundtrip/sun.docx roundtrip/writer.docx
cp roundtrip/sun.xlsx roundtrip/calc.xlsx
office pdf:writer_pdf_Export roundtrip/writer.docx writer.pdf
office pdf:calc_pdf_Export roundtrip/calc.xlsx calc.pdf
office pdf:draw_pdf_Export saved/sun.odg sun.pdf
