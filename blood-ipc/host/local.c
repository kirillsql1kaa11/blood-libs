/* One bounded, authenticated local message. All operations share an absolute deadline. */
#ifndef _WIN32
#define _GNU_SOURCE
#define _DARWIN_C_SOURCE
#endif
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
#define CAP 65544u
#define TIMEOUT (-2)
#define BUSY (-3)
#define DENIED (-4)
#define BAD (-5)
#define IO (-1)

static int good_name(const uint8_t *s,uint32_t n) {
    if (!s || !n || n>40) return 0;
    for (uint32_t i=0;i<n;i++) { unsigned c=s[i]; if (!(c=='-'||c=='_'||(c>='0'&&c<='9')||(c>='A'&&c<='Z')||(c>='a'&&c<='z'))) return 0; }
    return 1;
}
static int expected(const uint8_t *b) {
    if (b[0]!=66 || b[1]!=73 || b[2]!=1 || (b[3]!=1 && b[3]!=2)) return BAD;
    uint32_t n=((uint32_t)b[4]<<24)|((uint32_t)b[5]<<16)|((uint32_t)b[6]<<8)|b[7];
    return n>CAP-8 ? BAD : (int)(n+8);
}
static int text_ok(const uint8_t *s,size_t n) {
    for(size_t i=0;i<n;) {
        unsigned b=s[i++],len,cp,min;
        if(b<128) continue;
        if(b>=194 && b<=223) {len=1;cp=b&31;min=128;}
        else if(b>=224 && b<=239) {len=2;cp=b&15;min=2048;}
        else if(b>=240 && b<=244) {len=3;cp=b&7;min=65536;}
        else return 0;
        if(len>n-i) return 0;
        while(len--) {unsigned c=s[i++];if((c&192)!=128)return 0;cp=(cp<<6)|(c&63);}
        if(cp<min || cp>0x10ffff || (cp>=0xd800 && cp<=0xdfff))return 0;
    } return 1;
}
static int frame_ok(const uint8_t *b,uint32_t n) {return n>=8 && n<=CAP && expected(b)==(int)n && (b[3]!=1 || text_ok(b+8,n-8));}

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0601
#endif
#include <windows.h>
#include <sddl.h>
#include <wchar.h>
#include <stdlib.h>
typedef HANDLE channel;
static uint64_t ticks(void) {return GetTickCount64();}
static int remaining(uint64_t end) {uint64_t t=ticks();return t>=end ? 0 : (int)(end-t);}
/* Use the actual token user (not the process owner, which may be Administrators). */
static TOKEN_USER *user_of(HANDLE process) {
    HANDLE token; DWORD size=0; TOKEN_USER *u=NULL;
    if(!OpenProcessToken(process,TOKEN_QUERY,&token))return NULL;
    GetTokenInformation(token,TokenUser,NULL,0,&size);
    if(size && (u=(TOKEN_USER*)malloc(size)) && !GetTokenInformation(token,TokenUser,u,size,&size)) {free(u);u=NULL;}
    CloseHandle(token);return u;
}
static int same_process_user(ULONG pid,TOKEN_USER *mine) {
    HANDLE proc=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid);if(!proc)return 0;
    TOKEN_USER *other=user_of(proc);CloseHandle(proc);
    int ok=other && EqualSid(mine->User.Sid,other->User.Sid);free(other);return ok;
}
/* Stack OVERLAPPED/event storage must remain valid until cancellation completes. */
static int finish_io(HANDLE pipe,OVERLAPPED *ov,uint64_t end,DWORD *count) {
    DWORD res=WaitForSingleObject(ov->hEvent,(DWORD)remaining(end));
    if(res!=WAIT_OBJECT_0) {CancelIoEx(pipe,ov);GetOverlappedResult(pipe,ov,count,TRUE);return res==WAIT_TIMEOUT?TIMEOUT:IO;}
    return GetOverlappedResult(pipe,ov,count,FALSE)?0:IO;
}
static int exact(channel ch,uint8_t *buf,uint32_t n,int writing,uint64_t end) {
    while(n) {if(!remaining(end))return TIMEOUT;OVERLAPPED ov={0};DWORD cnt=0;ov.hEvent=CreateEventW(NULL,TRUE,FALSE,NULL);if(!ov.hEvent)return IO;
        BOOL ok=writing?WriteFile(ch,buf,n,&cnt,&ov):ReadFile(ch,buf,n,&cnt,&ov);int rc=0;
        if(!ok) {rc=GetLastError()==ERROR_IO_PENDING?finish_io(ch,&ov,end,&cnt):IO;}
        CloseHandle(ov.hEvent);if(rc<0)return rc;if(!cnt || cnt>n)return IO;buf+=cnt;n-=cnt;
    } return 0;
}
static int transfer(channel ch,uint8_t *buf,uint32_t n,int server,uint64_t end);
static int serve(const uint8_t *key,uint32_t len,uint8_t *buf,uint32_t n,int server,uint32_t timeout,uint32_t only_pid,uint32_t *observed) {
    uint64_t end=ticks()+timeout; wchar_t name[41]={0};for(uint32_t i=0;i<len;i++)name[i]=(wchar_t)key[i];int rc=IO;HANDLE pipe=INVALID_HANDLE_VALUE;
    TOKEN_USER *mine=user_of(GetCurrentProcess());LPWSTR sid=NULL;PSECURITY_DESCRIPTOR sd=NULL;
    if(observed)*observed=0;
    if(!mine || !ConvertSidToStringSidW(mine->User.Sid,&sid))goto done;
    wchar_t path[256];if(swprintf(path,256,L"\\\\.\\pipe\\blood-ipc-%ls-%ls",sid,name)<0)goto done;
    if(server) {
        wchar_t acl[256];if(swprintf(acl,256,L"D:P(A;;GA;;;%ls)",sid)<0)goto done;
        if(!ConvertStringSecurityDescriptorToSecurityDescriptorW(acl,SDDL_REVISION_1,&sd,NULL))goto done;
        SECURITY_ATTRIBUTES sa={sizeof(sa),sd,FALSE};
        pipe=CreateNamedPipeW(path,PIPE_ACCESS_DUPLEX|FILE_FLAG_FIRST_PIPE_INSTANCE|FILE_FLAG_OVERLAPPED,
            PIPE_TYPE_BYTE|PIPE_READMODE_BYTE|PIPE_WAIT|PIPE_REJECT_REMOTE_CLIENTS,1,CAP,CAP,0,&sa);
        if(pipe==INVALID_HANDLE_VALUE){DWORD e=GetLastError();rc=(e==ERROR_ACCESS_DENIED||e==ERROR_PIPE_BUSY)?BUSY:IO;goto done;}
        OVERLAPPED ov={0};ov.hEvent=CreateEventW(NULL,TRUE,FALSE,NULL);if(!ov.hEvent)goto done;
        DWORD unused=0;rc=0;if(!ConnectNamedPipe(pipe,&ov)){DWORD e=GetLastError();rc=e==ERROR_PIPE_CONNECTED?0:e==ERROR_IO_PENDING?finish_io(pipe,&ov,end,&unused):IO;}
        CloseHandle(ov.hEvent);if(rc<0)goto done;ULONG pid=0;
        if(!GetNamedPipeClientProcessId(pipe,&pid)||(only_pid && pid!=only_pid)||!same_process_user(pid,mine)||!pid){rc=DENIED;goto done;}if(observed)*observed=pid;
    } else {
        while(remaining(end)>0) {
            pipe=CreateFileW(path,GENERIC_READ|GENERIC_WRITE,0,NULL,OPEN_EXISTING,FILE_FLAG_OVERLAPPED|SECURITY_SQOS_PRESENT|SECURITY_IDENTIFICATION,NULL);
            if(pipe!=INVALID_HANDLE_VALUE)break; DWORD e=GetLastError();
            if(e!=ERROR_FILE_NOT_FOUND && e!=ERROR_PIPE_BUSY){rc=e==ERROR_ACCESS_DENIED?DENIED:IO;goto done;}
            DWORD wait=(DWORD)remaining(end);Sleep(wait>10?10:wait);
        }
        if(pipe==INVALID_HANDLE_VALUE){rc=TIMEOUT;goto done;} ULONG pid=0;
        if(!GetNamedPipeServerProcessId(pipe,&pid)||(only_pid && pid!=only_pid)||!same_process_user(pid,mine)||!pid){rc=DENIED;goto done;}if(observed)*observed=pid;
    }
    rc=transfer(pipe,buf,n,server,end);
done:
    if(pipe!=INVALID_HANDLE_VALUE)CloseHandle(pipe);
    if(sd)LocalFree(sd);if(sid)LocalFree(sid);free(mine);return rc;
}
#else
#include <sys/types.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <poll.h>
#include <errno.h>
#include <time.h>
#include <stdlib.h>
typedef int channel;
static uint64_t ticks(void) {struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static int remaining(uint64_t end) {uint64_t t=ticks();return t>=end?0:(int)(end-t);}
static int wait_fd(int fd,short events,uint64_t end) {
    for(;;){int left=remaining(end);if(!left)return TIMEOUT;struct pollfd p={fd,events,0};int rc=poll(&p,1,left);if(rc>0)return 0;if(!rc)return TIMEOUT;if(errno!=EINTR)return IO;}
}
static int configure(int fd) {
    int flags=fcntl(fd,F_GETFL);if(flags<0||fcntl(fd,F_SETFL,flags|O_NONBLOCK)<0||fcntl(fd,F_SETFD,FD_CLOEXEC)<0)return IO;
#ifdef SO_NOSIGPIPE
    int yes=1;if(setsockopt(fd,SOL_SOCKET,SO_NOSIGPIPE,&yes,sizeof(yes))<0)return IO;
#endif
    return 0;
}
static int new_sock(void) {
#if defined(__linux__)
    return socket(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0);
#else
    int s=socket(AF_UNIX,SOCK_STREAM,0);if(s>=0 && configure(s)<0){close(s);return -1;}return s;
#endif
}
static int trusted_peer(int fd,uint32_t only_pid,uint32_t *observed) {
#if defined(__linux__)
    struct ucred peer;socklen_t n=sizeof(peer);if(getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&peer,&n)!=0 || n!=sizeof(peer) || peer.uid!=geteuid() || peer.pid<=0)return 0;
    if(observed)*observed=(uint32_t)peer.pid;return !only_pid || (uint32_t)peer.pid==only_pid;
#elif defined(__APPLE__)
    uid_t uid;gid_t gid;if(getpeereid(fd,&uid,&gid)!=0 || uid!=geteuid())return 0;
    if(!only_pid && !observed)return 1;
#ifdef LOCAL_PEERPID
    pid_t pid=0;socklen_t size=sizeof(pid);if(getsockopt(fd,SOL_LOCAL,LOCAL_PEERPID,&pid,&size)!=0 || size!=sizeof(pid) || pid<=0)return 0;
    if(observed)*observed=(uint32_t)pid;return !only_pid || (uint32_t)pid==only_pid;
#else
    return 0;
#endif
#else
    (void)fd;(void)only_pid;(void)observed;return 0;
#endif
}
static int exact(int fd,uint8_t *buf,uint32_t n,int writing,uint64_t end) {
    while(n){int rc=wait_fd(fd,writing?POLLOUT:POLLIN,end);if(rc<0)return rc;
#ifdef MSG_NOSIGNAL
        int flags=MSG_NOSIGNAL;
#else
        int flags=0;
#endif
        ssize_t got=writing?send(fd,buf,n,flags):recv(fd,buf,n,0);
        if(got<0){if(errno==EINTR||errno==EAGAIN||errno==EWOULDBLOCK)continue;return IO;}if(!got)return IO;
        buf+=got;n-=(uint32_t)got;
    }return 0;
}
static int transfer(channel ch,uint8_t *buf,uint32_t n,int server,uint64_t end);
static int serve(const uint8_t *key,uint32_t len,uint8_t *buf,uint32_t n,int server,uint32_t timeout,uint32_t only_pid,uint32_t *observed) {
    uint64_t end=ticks()+timeout;char dir[64];struct sockaddr_un a;memset(&a,0,sizeof(a));a.sun_family=AF_UNIX;
    snprintf(dir,sizeof(dir),"/tmp/blood-ipc-%lu",(unsigned long)geteuid());
    int plen=snprintf(a.sun_path,sizeof(a.sun_path),"%s/%.*s",dir,(int)len,(const char*)key);if(plen<0||(size_t)plen>=sizeof(a.sun_path))return BAD;
    if(mkdir(dir,0700)<0&&errno!=EEXIST)return IO;
    struct stat ds;if(lstat(dir,&ds)<0||!S_ISDIR(ds.st_mode)||ds.st_uid!=geteuid()||(ds.st_mode&0777)!=0700)return DENIED;
    int listener=-1,fd=-1,rc=IO,bound=0;struct stat own;
    if(server) {
        listener=new_sock();if(listener<0)goto done;
        if(bind(listener,(struct sockaddr*)&a,sizeof(a))<0){rc=errno==EADDRINUSE?BUSY:IO;goto done;}
        if(lstat(a.sun_path,&own)<0 || !S_ISSOCK(own.st_mode) || own.st_uid!=geteuid())goto done;
        bound=1;if(chmod(a.sun_path,0600)<0||listen(listener,1)<0)goto done;
        for(;;){rc=wait_fd(listener,POLLIN,end);if(rc<0)goto done;fd=accept(listener,NULL,NULL);if(fd>=0)break;if(errno!=EINTR&&errno!=EAGAIN&&errno!=EWOULDBLOCK){rc=IO;goto done;}}
        if(configure(fd)<0){rc=IO;goto done;}
    } else {
        for(;;) { if(!remaining(end)){rc=TIMEOUT;goto done;}fd=new_sock();if(fd<0)goto done;
            if(connect(fd,(struct sockaddr*)&a,sizeof(a))==0)break;
            int e=errno;if(e==EINPROGRESS){rc=wait_fd(fd,POLLOUT,end);if(rc<0)goto done;socklen_t el=sizeof(e);if(getsockopt(fd,SOL_SOCKET,SO_ERROR,&e,&el)<0){rc=IO;goto done;}if(!e)break;}
            close(fd);fd=-1;if(e!=ENOENT&&e!=ECONNREFUSED&&e!=EAGAIN&&e!=EINTR){rc=e==EACCES?DENIED:IO;goto done;}
            int delay=remaining(end);poll(NULL,0,delay>10?10:delay);
        }
    }
    if(!trusted_peer(fd,only_pid,observed)){rc=DENIED;goto done;}
    rc=transfer(fd,buf,n,server,end);
done:
    if(fd>=0)close(fd);
    if(listener>=0)close(listener);
    if(bound){struct stat now;if(lstat(a.sun_path,&now)==0 && S_ISSOCK(now.st_mode) && now.st_dev==own.st_dev && now.st_ino==own.st_ino)unlink(a.sun_path);}
    return rc;
}
#endif
/* Positive transport receipt prevents success on abandoned/busy listeners. */
static int transfer(channel ch,uint8_t *buf,uint32_t n,int server,uint64_t end) {
    uint8_t ack=0xac;int rc;
    if(!server) {
        rc=exact(ch,buf,n,1,end); if(rc<0)return rc;
        ack=0; rc=exact(ch,&ack,1,0,end); if(rc<0)return rc;
        if(ack!=0xac)return BAD;
        ack=0xad; return exact(ch,&ack,1,1,end);
    }
    if(n<8)return BAD;
    rc=exact(ch,buf,8,0,end); if(rc<0)return rc;
    int len=expected(buf); if(len<0||(uint32_t)len>n)return BAD;
    rc=exact(ch,buf+8,(uint32_t)len-8,0,end); if(rc<0)return rc;
    if(!frame_ok(buf,(uint32_t)len))return BAD;
    rc=exact(ch,&ack,1,1,end); if(rc<0)return rc;
    /* Do not close the last Windows pipe server handle before the client read its receipt. */
    rc=exact(ch,&ack,1,0,end); return rc<0?rc:ack==0xad?len:BAD;
}
int32_t bipc_send(const uint8_t *name,uint32_t n,const uint8_t *frame,uint32_t size,uint32_t ms) {
    if(!good_name(name,n)||!ms||ms>60000||!frame||!frame_ok(frame,size))return BAD;
    return serve(name,n,(uint8_t*)frame,size,0,ms,0,NULL);
}
int32_t bipc_receive(const uint8_t *name,uint32_t n,uint8_t *frame,uint32_t cap,uint32_t ms) {
    if(!good_name(name,n)||!ms||ms>60000||!frame||cap>CAP||cap<8)return BAD;
    return serve(name,n,frame,cap,1,ms,0,NULL);
}

/* OS identity, never an identity stated by the message. An optional PID narrows
 * same-user policy for the lifetime of a known process; a PID is not a permanent identity. */
int32_t bipc_send_checked(const uint8_t *name,uint32_t n,const uint8_t *frame,uint32_t size,uint32_t ms,uint32_t pid,uint32_t *observed) {
    if(!good_name(name,n)||!ms||ms>60000||!frame||!frame_ok(frame,size))return BAD;
    return serve(name,n,(uint8_t*)frame,size,0,ms,pid,observed);
}
int32_t bipc_receive_checked(const uint8_t *name,uint32_t n,uint8_t *frame,uint32_t cap,uint32_t ms,uint32_t pid,uint32_t *observed) {
    if(!good_name(name,n)||!ms||ms>60000||!frame||cap>CAP||cap<8)return BAD;
    return serve(name,n,frame,cap,1,ms,pid,observed);
}
uint64_t bipc_clock_ms(void){return ticks();}
uint32_t bipc_process_id(void){
#ifdef _WIN32
    return (uint32_t)GetCurrentProcessId();
#else
    return (uint32_t)getpid();
#endif
}
