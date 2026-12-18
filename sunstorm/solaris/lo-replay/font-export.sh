set -eu
# Solaris libtool does not promote symbols compiled with hidden visibility.
sed -i 's/filter-out MACOSX,$(OS))/filter-out MACOSX SOLARIS,$(OS))/' /src/external/fontconfig/ExternalProject_fontconfig.mk
