#include <sys/types.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <pthread.h>
#include <synch.h>
#include <dirent.h>
#include <stddef.h>
#define SIZE(n,t) char n[sizeof(t)]
SIZE(file_offset,off_t);
SIZE(file_stat,struct stat);
SIZE(fs_stat,struct statvfs);
SIZE(directory_entry,struct dirent);
SIZE(pthread_mutex,pthread_mutex_t);
SIZE(native_rwlock,rwlock_t);
char stat_size_offset[offsetof(struct stat,st_size)];
char dirent_name_offset[offsetof(struct dirent,d_name)];
