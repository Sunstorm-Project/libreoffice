# SPDX-License-Identifier: MPL-2.0
# Sourced by the mutex test and the SPARC desktop linker.
mutex_flags=(-Wl,--wrap=pthread_mutex{attr_settype,attr_gettype,attr_destroy,_init,_destroy,_lock,_trylock,_unlock})
