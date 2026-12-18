set -eu
sed -i 's@CPPFLAGS=\x27$(curl_CPPFLAGS)\x27@LIBS="-lrt -lpthread -ldl -lnsl -lsocket" CPPFLAGS=\x27$(curl_CPPFLAGS)\x27@' /src/external/curl/ExternalProject_curl.mk
