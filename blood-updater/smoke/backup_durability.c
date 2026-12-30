/* Linux-only child-process fault injection for synthetic temporary update files.
 * Delegates every operation to libc except the explicitly injected EIO.
 * Never load this fixture into a real updater or unrelated process. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <unistd.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
static int backup_flushes=0;
static int target_renames=0;
static void count_target(const char *b) {
 size_t n=strlen(b);
 if(n>=8 && !strcmp(b+n-8,"/App.exe"))target_renames++;
}
static int fdlog(const char *call,int fd) {
 char proc[40],target[2048];
 snprintf(proc,sizeof proc,"/proc/self/fd/%d",fd);
 ssize_t n=readlink(proc,target,sizeof target-1);
 if(n<0)n=0;
 target[n]=0;
 fprintf(stderr,"%s(%s)\n",call,target);
 if(strstr(target,".blood-prev"))backup_flushes++;
 if(getenv("UPD_AUDIT_FAIL_ROLLBACK") && target_renames>=1 && strstr(target,".blood-prev")) {
  fprintf(stderr,"injected EIO on rollback backup flush\n");errno=EIO;return -1;
 }
 if(getenv("UPD_AUDIT_FAIL_BACKUP") && strstr(target,".blood-prev")) {
  fprintf(stderr,"injected EIO on backup flush\n");errno=EIO;return -1;
 }
 struct stat st;
 if((getenv("UPD_AUDIT_FAIL_PARENT") || (getenv("UPD_AUDIT_FAIL_AFTER_BACKUP_PARENT") && backup_flushes>0)) && fstat(fd,&st)==0 && S_ISDIR(st.st_mode)) {
  fprintf(stderr,"injected EIO on parent flush\n");errno=EIO;return -1;
 }
 return 0;
}
int fsync(int fd) {
 int (*real)(int)=dlsym(RTLD_NEXT,"fsync");
 if(fdlog("fsync",fd))return -1;
 return real(fd);
}
int fdatasync(int fd) {
 int (*real)(int)=dlsym(RTLD_NEXT,"fdatasync");
 if(fdlog("fdatasync",fd))return -1;
 return real(fd);
}
int rename(const char*a,const char*b) {
 int (*real)(const char*,const char*)=dlsym(RTLD_NEXT,"rename");
 fprintf(stderr,"rename(%s, %s)\n",a,b);
 int rc=real(a,b); if(rc==0)count_target(b); return rc;
}
int renameat(int fa,const char*a,int fb,const char*b) {
 int (*real)(int,const char*,int,const char*)=dlsym(RTLD_NEXT,"renameat");
 fprintf(stderr,"renameat(%s, %s)\n",a,b);
 int rc=real(fa,a,fb,b); if(rc==0)count_target(b); return rc;
}
