#!/bin/bash
set -eu
sed -i '/else ifeq ($(CPUNAME),SPARC)$/,/^endif$/s/NETBSD OPENBSD,/NETBSD OPENBSD SOLARIS,/' /src/bridges/Library_cpp_uno.mk
