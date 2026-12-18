umask 077
ulimit -c 0
export HOME=$PWD TMPDIR=$PWD PATH=/usr/bin:/usr/sbin:/opt/sst/bin:/usr/openwin/bin LC_ALL=C
unset DISPLAY LD_LIBRARY_PATH FONTCONFIG_FILE FONTCONFIG_PATH
set -e
echo "65a2cfb5e57c0ed5376c03adaa25a191e7b0b07cf62f12e87c755fe9163c807b  launch.tar" | sha256sum -c -
/opt/sst/bin/tar mxf launch.tar
sha256sum -c - <<'LIST'
b99187f24d2d674248d70c61a49ab49e2027c2644abf7700da81e4c6b1d465c4  libreoffice/program/sbase
29e7b2ec9650ab27f80bd4d9570e05d1501ad6d1f085edc5e633ae878aa99918  libreoffice/program/scalc
6bdd1e5fbae2a233bbdfac9dbfcee8574f2b9e6b0b2b7fc268f5484e0635a6b4  libreoffice/program/sdraw
50566b75a387afc94b944a8cbddbb2353f67998b9e38309372ed86afdbfd015f  libreoffice/program/simpress
62ded3e617699e499c064f43031fa675f1bc5052f8a15cc19ee79941c3189e83  libreoffice/program/smath
6d141296059e9b617ef8bee631e7819f0d52efa629a1b2f8e6763a7b608790fb  libreoffice/program/soffice
cb5a0ea03de088303f1312c34e19aea399f6a3695c6edd310104c4d8e3898e22  libreoffice/program/swriter
LIST
./libreoffice/program/soffice "-env:UserInstallation=file://$PWD/profile" --headless --version
