set -eu
# The SDK exports GNU-style qsort_r with the context argument last.
sed -i 's/CFLAGS="$(CFLAGS) \\$/CFLAGS="$(CFLAGS) -D_GNU_SOURCE \\/' /src/external/redland/ExternalProject_raptor.mk
