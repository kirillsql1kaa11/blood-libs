/* blood-sysinfo v1 ABI; caller-owned, reentrant, no environment variables, subprocesses or identifiers. */
#if defined(__linux__)
#define _POSIX_C_SOURCE 200809L
#endif
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <time.h>

typedef struct { uint64_t arch,threads,ticks,idle,ram,ram_avail,disk,disk_avail,power,charge; } sample_t;
enum { POWER_KNOWN=1, BAT_PRESENT=2, AC_KNOWN=4, AC_YES=8, CHG_KNOWN=16, CHG_YES=32 };
static uint64_t process_arch(void){
#if defined(__aarch64__) || defined(_M_ARM64)
 return 4;
#elif defined(__x86_64__) || defined(_M_X64)
 return 2;
#elif defined(__i386__) || defined(_M_IX86)
 return 1;
#elif defined(__arm__) || defined(_M_ARM)
 return 3;
#elif defined(__riscv) && __riscv_xlen==64
 return 5;
#else
 return 0;
#endif
}

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
static uint64_t filetime(FILETIME t){return ((uint64_t)t.dwHighDateTime<<32)|t.dwLowDateTime;}
static void storage(sample_t *o,const char *p){
 int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,p,-1,NULL,0); if(n<=0)return;
 wchar_t *w=(wchar_t*)malloc((size_t)n*sizeof *w); if(!w)return;
 if(MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,p,-1,w,n)==n){
  ULARGE_INTEGER available,total;
  if(GetDiskFreeSpaceExW(w,&available,&total,NULL)){o->disk=total.QuadPart; o->disk_avail=available.QuadPart;}
 } free(w);
}
static void system_sample(sample_t *o,int power){
 o->threads=GetActiveProcessorCount(ALL_PROCESSOR_GROUPS);
 /* GetSystemTimes samples only the calling group on machines with multiple processor groups. */
 FILETIME i,k,u;
 if(GetActiveProcessorGroupCount()==1 && GetSystemTimes(&i,&k,&u)){
  uint64_t kernel=filetime(k),user=filetime(u); if(kernel<=UINT64_MAX-user){o->ticks=kernel+user;o->idle=filetime(i);}
 }
 MEMORYSTATUSEX m={0};m.dwLength=sizeof m;
 if(GlobalMemoryStatusEx(&m)){o->ram=m.ullTotalPhys;o->ram_avail=m.ullAvailPhys;}
 SYSTEM_POWER_STATUS p;
 if(power && GetSystemPowerStatus(&p) && p.BatteryFlag!=255){
  o->power=POWER_KNOWN;
  if(p.ACLineStatus<=1){o->power|=AC_KNOWN;if(p.ACLineStatus)o->power|=AC_YES;}
  if(!(p.BatteryFlag&128)){
   o->power|=BAT_PRESENT|CHG_KNOWN;if(p.BatteryFlag&8)o->power|=CHG_YES;
   if(p.BatteryLifePercent<=100)o->charge=p.BatteryLifePercent;
  }
 }
}
#elif defined(__APPLE__) || defined(__linux__)
#include <unistd.h>
#include <sys/statvfs.h>
static int multiply(uint64_t a,uint64_t b,uint64_t *v){if(b!=0 && a>UINT64_MAX/b)return 0;*v=a*b;return 1;}
static void storage(sample_t *o,const char *p){
 struct statvfs v;if(statvfs(p,&v))return;
 uint64_t unit=v.f_frsize?v.f_frsize:v.f_bsize, total,available;
 if(multiply(v.f_blocks,unit,&total)&&multiply(v.f_bavail,unit,&available)&&available<=total){o->disk=total;o->disk_avail=available;}
}
#if defined(__linux__)
#include <stdio.h>
#include <dirent.h>
#include <fcntl.h>
#include <errno.h>
#include <ctype.h>
/* Exact integers, overflow checked (no signed/locale-dependent parsing). */
static int number(const char **s,uint64_t *v){
 const char *p=*s;while(*p==' '||*p=='\t')p++;
 if(*p<'0'||*p>'9')return 0;
 uint64_t n=0;do {unsigned d=(unsigned)(*p++-'0');if(n>(UINT64_MAX-d)/10)return 0;n=n*10+d;} while(*p>='0'&&*p<='9');
 *s=p;*v=n;return 1;
}
static void parse_cpu(const char *p,sample_t *o){
 if(strncmp(p,"cpu",3)||(p[3]!=' '&&p[3]!='\t'))return;
 p+=3;uint64_t total=0,idle=0;unsigned i;
 /* user, nice, system, idle, iowait, irq, softirq, steal; guest time already included in user/nice. */
 for(i=0;i<8;i++){
  while(*p==' '||*p=='\t')p++;
  if(!*p||*p=='\n')break;
  uint64_t n;if(!number(&p,&n)||n>UINT64_MAX-total||(*p && !isspace((unsigned char)*p)))return;
  total+=n;if(i==3||i==4)idle+=n;
 }
 if(i>=4){o->ticks=total;o->idle=idle;}
}
static int kb_value(const char *p,uint64_t *bytes){
 uint64_t k;if(!number(&p,&k))return 0;while(*p==' '||*p=='\t')p++;
 if(strncmp(p,"kB",2))return 0;
 p+=2;while(isspace((unsigned char)*p))p++;
 return !*p && multiply(k,1024,bytes);
}
static void parse_mem(FILE *f,sample_t *o){
 char line[256];uint64_t total=0,avail=0;int t=0,a=0;
 while(fgets(line,sizeof line,f)){
  if(!strncmp(line,"MemTotal:",9))t=kb_value(line+9,&total);
  else if(!strncmp(line,"MemAvailable:",13))a=kb_value(line+13,&avail);
 }
 if(t&&a&&avail<=total){o->ram=total;o->ram_avail=avail;}
}
static int prop(int dir,const char *name,char *out,size_t cap){
 int fd=openat(dir,name,O_RDONLY|O_CLOEXEC);if(fd<0)return 0;
 ssize_t n=read(fd,out,cap-1);close(fd);if(n<=0||n==(ssize_t)(cap-1))return 0;
 while(n>0&&isspace((unsigned char)out[n-1]))n--;
 out[n]=0;return n>0;
}
static void linux_power(int parent,sample_t *o){
 /* fdopendir takes ownership. Readdir failure must not be interpreted as no battery. */
 DIR *dp=fdopendir(parent);if(!dp){close(parent);return;}
 unsigned bats=0;int ac_seen=0,ac=0,all_status=1,charging=0,complete=1;uint64_t percent=101;
 for(;;){
  errno=0;struct dirent *entry=readdir(dp);if(!entry){if(errno)complete=0;break;}if(entry->d_name[0]=='.')continue;
  int fd=openat(dirfd(dp),entry->d_name,O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(fd<0){complete=0;continue;}
  char type[64],v[64];
  if(!prop(fd,"type",type,sizeof type)){complete=0;close(fd);continue;}
  if(prop(fd,"scope",v,sizeof v)&&!strcmp(v,"Device")){close(fd);continue;}
  if(!strcmp(type,"Battery")){
   if(prop(fd,"present",v,sizeof v)&&!strcmp(v,"0")){close(fd);continue;}
   bats++;
   if(prop(fd,"capacity",v,sizeof v)){const char *q=v;uint64_t n;if(number(&q,&n)&&!*q&&n<=100)percent=n;}
   if(prop(fd,"status",v,sizeof v)){
    if(!strcmp(v,"Charging"))charging=1;
    else if(strcmp(v,"Discharging")&&strcmp(v,"Full")&&strcmp(v,"Not charging"))all_status=0;
   }else all_status=0;
  }else if(!strcmp(type,"Mains")||!strncmp(type,"USB",3)||!strcmp(type,"Wireless")){
   if(prop(fd,"online",v,sizeof v)&&(!strcmp(v,"0")||!strcmp(v,"1"))){ac_seen=1;if(v[0]=='1')ac=1;}
  }
  close(fd);
 }
 closedir(dp);if(!complete)return;
 o->power=POWER_KNOWN|(bats?BAT_PRESENT:0)|(ac_seen?AC_KNOWN:0)|(ac?AC_YES:0);
 if(bats&&(all_status||charging))o->power|=CHG_KNOWN|(charging?CHG_YES:0);
 if(bats==1)o->charge=percent;
}
static void system_sample(sample_t *o,int power){
 long n=sysconf(_SC_NPROCESSORS_ONLN);if(n>0)o->threads=(uint64_t)n;
 FILE *f=fopen("/proc/stat","r");if(f){char line[512];if(fgets(line,sizeof line,f))parse_cpu(line,o);fclose(f);}
 f=fopen("/proc/meminfo","r");if(f){parse_mem(f,o);fclose(f);}
 if(!power)return;
 int fd=open("/sys/class/power_supply",O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(fd>=0)linux_power(fd,o);
}
#else /* macOS */
#include <sys/sysctl.h>
#include <mach/mach.h>
#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/ps/IOPowerSources.h>
#include <IOKit/ps/IOPSKeys.h>
static int cfnum(CFDictionaryRef d,CFStringRef k,int64_t *out){
 CFTypeRef n=CFDictionaryGetValue(d,k);return n&&CFGetTypeID(n)==CFNumberGetTypeID()&&CFNumberGetValue(n,kCFNumberSInt64Type,out);
}
static void mac_power(sample_t *o){
 CFTypeRef snap=IOPSCopyPowerSourcesInfo();if(!snap)return;
 CFArrayRef a=IOPSCopyPowerSourcesList(snap);if(!a){CFRelease(snap);return;}
 unsigned bats=0;int statuses=1,charging=0,complete=1;uint64_t pct=101;
 for(CFIndex k=0;k<CFArrayGetCount(a);k++){
  CFDictionaryRef d=IOPSGetPowerSourceDescription(snap,CFArrayGetValueAtIndex(a,k));if(!d){complete=0;continue;}
  CFTypeRef t=CFDictionaryGetValue(d,CFSTR(kIOPSTypeKey));if(!t||!CFEqual(t,CFSTR(kIOPSInternalBatteryType)))continue;
  if(CFDictionaryGetValue(d,CFSTR(kIOPSIsPresentKey))==kCFBooleanFalse)continue;
  bats++; int64_t cur=0,max=0;
  if(cfnum(d,CFSTR(kIOPSCurrentCapacityKey),&cur)&&cfnum(d,CFSTR(kIOPSMaxCapacityKey),&max)&&max>0&&cur>=0&&cur<=max)
   pct=(uint64_t)((double)cur*100.0/(double)max+0.5);
  CFTypeRef c=CFDictionaryGetValue(d,CFSTR(kIOPSIsChargingKey));if(c==kCFBooleanTrue)charging=1;else if(c!=kCFBooleanFalse)statuses=0;
 }
 if(complete){
  o->power=POWER_KNOWN|(bats?BAT_PRESENT:0);CFStringRef source=IOPSGetProvidingPowerSourceType(snap);
  if(source&&CFEqual(source,CFSTR(kIOPSACPowerValue)))o->power|=AC_KNOWN|AC_YES;
  else if(source&&CFEqual(source,CFSTR(kIOPSBatteryPowerValue)))o->power|=AC_KNOWN;
  if(bats&&(statuses||charging))o->power|=CHG_KNOWN|(charging?CHG_YES:0);
  if(bats==1)o->charge=pct;
 } CFRelease(a);CFRelease(snap);
}
static void system_sample(sample_t *o,int power){
 long n=sysconf(_SC_NPROCESSORS_ONLN);if(n>0)o->threads=(uint64_t)n;
 mach_port_t host=mach_host_self(); host_cpu_load_info_data_t c;
 mach_msg_type_number_t count=HOST_CPU_LOAD_INFO_COUNT;
 if(host_statistics(host,HOST_CPU_LOAD_INFO,(host_info_t)&c,&count)==KERN_SUCCESS){
  for(unsigned k=0;k<CPU_STATE_MAX;k++)o->ticks+=c.cpu_ticks[k];
  o->idle=c.cpu_ticks[CPU_STATE_IDLE];
 }
 uint64_t total=0,avail=0;size_t len=sizeof total;vm_size_t pagesz=0;
 vm_statistics64_data_t vm;count=HOST_VM_INFO64_COUNT;
 if(!sysctlbyname("hw.memsize",&total,&len,NULL,0)&&host_page_size(host,&pagesz)==KERN_SUCCESS&&
    host_statistics64(host,HOST_VM_INFO64,(host_info64_t)&vm,&count)==KERN_SUCCESS&&
    multiply((uint64_t)vm.free_count+vm.inactive_count,pagesz,&avail)&&avail<=total){o->ram=total;o->ram_avail=avail;}
 mach_port_deallocate(mach_task_self(),host);if(power)mac_power(o);
}
#endif
#else
static void storage(sample_t *o,const char *p){(void)o;(void)p;}
static void system_sample(sample_t *o,int power){(void)o;(void)power;}
#endif

/* Mode 0 samples all metrics and cwd. Mode 1 reads only the volume for an explicit directory. */
uint32_t blood_sysinfo_snapshot(uint32_t mode,const uint8_t *path,uint64_t len,sample_t *o){
 if(!o)return 0;
 memset(o,0,sizeof *o);o->charge=101;
 if(mode==0){o->arch=process_arch();system_sample(o,1);storage(o,".");return 1;}
 if(mode!=1||!path||len==0||len>32767||memchr(path,0,(size_t)len))return 0;
 char *copy=malloc((size_t)len+1);if(!copy)return 0;memcpy(copy,path,(size_t)len);copy[len]=0;
 storage(o,copy);free(copy);return o->disk!=0;
}

/* V2: caller-driven sampling only. Indices/paths used internally do not leave the host.
 * Values are optional. An identity-set token (not a device ID) invalidates rates after hotplug. */
typedef struct {uint64_t clock_ms,flags,ticks,idle,ram,ram_avail,disk_r,disk_w,disk_set,net_r,net_w,net_set;} counters_t;
enum {CPU=1,MEM=2,DISK=4,NET=8};
typedef struct {uint64_t vendor,device,dedicated,used,known;} graphics_t;
#if defined(__linux__) || defined(_WIN32)
static int add_u64(uint64_t *a,uint64_t b){if(UINT64_MAX-*a<b)return 0;*a+=b;return 1;}
static uint64_t mix_key(uint64_t v){v^=v>>30;v*=UINT64_C(0xbf58476d1ce4e5b9);v^=v>>27;return v*UINT64_C(0x94d049bb133111eb);}
#endif
#if defined(__linux__)
#include <time.h>
static void linux_disk(const char *path,counters_t *o){
 DIR *dp=opendir(path);if(!dp)return;
 int ok=1;unsigned count=0;uint64_t r=0,w=0,set=0;
 for(;;){errno=0;struct dirent *e=readdir(dp);if(!e){if(errno)ok=0;break;}
  if(e->d_name[0]=='.')continue;
  int fd=openat(dirfd(dp),e->d_name,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
  if(fd<0){ok=0;break;}
  if(faccessat(fd,"device",F_OK,0)){close(fd);continue;} /* Whole device, not a partition or stacked virtual device. */
  char line[512],dev[64];const char *p=line;uint64_t stat[7],major,minor;
  if(!prop(fd,"stat",line,sizeof line)||!prop(fd,"dev",dev,sizeof dev)){close(fd);ok=0;break;}close(fd);
  for(unsigned i=0;i<7;i++)if(!number(&p,&stat[i])){ok=0;break;}
  if(!ok)break;
  p=dev;if(!number(&p,&major)||*p++!=':'||!number(&p,&minor)||*p||major>UINT32_MAX||minor>UINT32_MAX||
     stat[2]>UINT64_MAX/512||stat[6]>UINT64_MAX/512||!add_u64(&r,stat[2]*512)||!add_u64(&w,stat[6]*512)){ok=0;break;}
  set+=mix_key((major<<32)|minor);count++;
 }
 closedir(dp);if(ok&&count){o->flags|=DISK;o->disk_r=r;o->disk_w=w;o->disk_set=set;}
}
static void linux_net(const char *path,counters_t *o){
 FILE *f=fopen(path,"r");if(!f)return;
 char buf[512];unsigned count=0;uint64_t rx=0,tx=0,set=0;int ok=1;
 while(fgets(buf,sizeof buf,f)){
  char *colon=strrchr(buf,':');if(!colon)continue;char *name=buf;while(*name==' ')name++;
  *colon=0;if(!strcmp(name,"lo"))continue;
  if(!*name||strlen(name)>63||strchr(name,'/')){ok=0;break;}
  const char *p=colon+1;uint64_t fields[9]={0};for(unsigned k=0;k<9;k++)if(!number(&p,&fields[k])){ok=0;break;}
  if(!ok||!add_u64(&rx,fields[0])||!add_u64(&tx,fields[8])){ok=0;break;}
  uint64_t key=5381;for(const char *n=name;*n;n++)key=key*33+(unsigned char)*n;set+=mix_key(key);count++;
 }
 if(ferror(f))ok=0;
 fclose(f);if(ok&&count){o->flags|=NET;o->net_r=rx;o->net_w=tx;o->net_set=set;}
}
static int numeric_file(int dir,const char *name,int base,uint64_t *out){
 char s[96];if(!prop(dir,name,s,sizeof s)||s[0]=='-'||s[0]=='+')return 0;
 char *end=NULL;errno=0;unsigned long long v=strtoull(s,&end,base);if(errno||end==s||*end)return 0;
 *out=v;return 1;
}
static int graphics(graphics_t *out,uint32_t cap,uint8_t *names){
 DIR *dp=opendir("/sys/class/drm");if(!dp)return -1;
 unsigned count=0;
 for(struct dirent *e;(e=readdir(dp));){
  if(strncmp(e->d_name,"card",4)||!isdigit((unsigned char)e->d_name[4]))continue;
  const char *suffix=e->d_name+4;while(isdigit((unsigned char)*suffix))suffix++;
  if(*suffix)continue;
  if(count==cap){closedir(dp);return -1;}
  int card=openat(dirfd(dp),e->d_name,O_CLOEXEC|O_DIRECTORY|O_RDONLY);if(card<0){closedir(dp);return -1;}
  int dev=openat(card,"device",O_DIRECTORY|O_CLOEXEC|O_RDONLY);close(card);if(dev<0)continue;
  char model[256];if(prop(dev,"product_name",model,sizeof model))memcpy(names+count*256,model,strlen(model)+1);
  graphics_t *g=out+count++;if(numeric_file(dev,"vendor",0,&g->vendor)&&numeric_file(dev,"device",0,&g->device))g->known|=1;
  if(numeric_file(dev,"mem_info_vram_total",10,&g->dedicated))g->known|=2;
  if(numeric_file(dev,"mem_info_vram_used",10,&g->used))g->known|=4;
  close(dev);
 }
 closedir(dp);return (int)count;
}
#elif defined(_WIN32)
/* System libraries are resolved at runtime so an optional interface never prevents startup. */
#define COBJMACROS
#include <winsock2.h>
#include <ws2tcpip.h>
#include <iphlpapi.h>
#include <netioapi.h>
#include <dxgi.h>
#include <wchar.h>
#include <pdh.h>
static void windows_net(counters_t *o){
 HMODULE lib=LoadLibraryExW(L"iphlpapi.dll",NULL,LOAD_LIBRARY_SEARCH_SYSTEM32);if(!lib)return;
 typedef NETIO_STATUS (WINAPI *get_table)(PMIB_IF_TABLE2*);
 typedef VOID (WINAPI *free_table)(PVOID);
 get_table get=(get_table)(uintptr_t)GetProcAddress(lib,"GetIfTable2");
 free_table release=(free_table)(uintptr_t)GetProcAddress(lib,"FreeMibTable");
 PMIB_IF_TABLE2 table=NULL;
 if(get&&release&&get(&table)==NO_ERROR&&table){
  uint64_t r=0,w=0,set=0;unsigned n=0;int ok=1;
  for(ULONG i=0;i<table->NumEntries;i++){const MIB_IF_ROW2 *row=table->Table+i;
   if(row->Type==IF_TYPE_SOFTWARE_LOOPBACK||row->OperStatus!=IfOperStatusUp)continue;
   if(!add_u64(&r,row->InOctets)||!add_u64(&w,row->OutOctets)){ok=0;break;}
   set+=mix_key(row->InterfaceLuid.Value);n++;
  }
  release(table);if(n&&ok){o->flags|=NET;o->net_r=r;o->net_w=w;o->net_set=set;}
 }
 FreeLibrary(lib);
}
static void windows_disk(counters_t *o){
 HMODULE p=LoadLibraryExW(L"pdh.dll",NULL,LOAD_LIBRARY_SEARCH_SYSTEM32);if(!p)return;
 typedef PDH_STATUS (WINAPI *open_q)(LPCWSTR,DWORD_PTR,PDH_HQUERY*);
 typedef PDH_STATUS (WINAPI *add_c)(PDH_HQUERY,LPCWSTR,DWORD_PTR,PDH_HCOUNTER*);
 typedef PDH_STATUS (WINAPI *collect_q)(PDH_HQUERY);
 typedef PDH_STATUS (WINAPI *raw_c)(PDH_HCOUNTER,LPDWORD,PPDH_RAW_COUNTER);
 typedef PDH_STATUS (WINAPI *close_q)(PDH_HQUERY);
 open_q open=(open_q)(uintptr_t)GetProcAddress(p,"PdhOpenQueryW");add_c add=(add_c)(uintptr_t)GetProcAddress(p,"PdhAddEnglishCounterW");
 collect_q collect=(collect_q)(uintptr_t)GetProcAddress(p,"PdhCollectQueryData");raw_c read=(raw_c)(uintptr_t)GetProcAddress(p,"PdhGetRawCounterValue");
 close_q close=(close_q)(uintptr_t)GetProcAddress(p,"PdhCloseQuery");PDH_HQUERY q=NULL;
 if(open&&add&&collect&&read&&close&&!open(NULL,0,&q)){
  PDH_HCOUNTER r,w;PDH_RAW_COUNTER a,b;
  if(!add(q,L"\\PhysicalDisk(_Total)\\Disk Read Bytes/sec",0,&r)&&!add(q,L"\\PhysicalDisk(_Total)\\Disk Write Bytes/sec",0,&w)&&!collect(q)&&
     !read(r,NULL,&a)&&!read(w,NULL,&b)&&a.CStatus<=1&&b.CStatus<=1&&a.FirstValue>=0&&b.FirstValue>=0){
    o->flags|=DISK;o->disk_r=(uint64_t)a.FirstValue;o->disk_w=(uint64_t)b.FirstValue;
  }close(q);
 }FreeLibrary(p);
}
static int graphics(graphics_t *out,uint32_t cap,uint8_t *names){
 HMODULE lib=LoadLibraryExW(L"dxgi.dll",NULL,LOAD_LIBRARY_SEARCH_SYSTEM32);if(!lib)return -1;
 typedef HRESULT (WINAPI *make_fn)(REFIID,void**);make_fn make=(make_fn)(uintptr_t)GetProcAddress(lib,"CreateDXGIFactory1");
 const GUID iid={0x770aae78,0xf26f,0x4dba,{0xa8,0x29,0x25,0x3c,0x83,0xd1,0xb3,0x87}};
 IDXGIFactory1 *f=NULL;int n=-1;
 if(make&&SUCCEEDED(make(&iid,(void**)&f))&&f){n=0;
  for(UINT i=0;;i++){IDXGIAdapter1 *a=NULL;HRESULT h=f->lpVtbl->EnumAdapters1(f,i,&a);if(h==DXGI_ERROR_NOT_FOUND)break;
   if(FAILED(h)||!a){n=-1;break;}DXGI_ADAPTER_DESC1 d;h=a->lpVtbl->GetDesc1(a,&d);a->lpVtbl->Release(a);
   if(FAILED(h)){n=-1;break;}if(d.Flags&DXGI_ADAPTER_FLAG_SOFTWARE)continue;
   if((unsigned)n==cap){n=-1;break;}if(!wmemchr(d.Description,0,128)||!WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,d.Description,-1,(char*)names+(size_t)n*256,256,NULL,NULL))names[(size_t)n*256]=0;
   out[n++]=(graphics_t){d.VendorId,d.DeviceId,d.DedicatedVideoMemory,0,3};
  }f->lpVtbl->Release(f);
 }FreeLibrary(lib);return n;
}
#endif
uint32_t blood_sysinfo_counters(counters_t *out){
 if(!out)return 0;
 memset(out,0,sizeof *out);sample_t b={0};system_sample(&b,0);
 if(b.ticks&&b.idle<=b.ticks){out->flags|=CPU;out->ticks=b.ticks;out->idle=b.idle;}
 if(b.ram&&b.ram_avail<=b.ram){out->flags|=MEM;out->ram=b.ram;out->ram_avail=b.ram_avail;}
#if defined(_WIN32)
 out->clock_ms=GetTickCount64();windows_net(out);windows_disk(out);return 1;
#elif defined(__linux__) || defined(__APPLE__)
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;
 out->clock_ms=(uint64_t)t.tv_sec*1000+(uint64_t)t.tv_nsec/1000000;
#if defined(__linux__)
 linux_disk("/sys/block",out);linux_net("/proc/net/dev",out);
#endif
 return 1;
#else
 return 0;
#endif
}
int32_t blood_sysinfo_graphics(uint64_t *out,uint32_t words,uint8_t *names,uint32_t namebytes){
#if defined(_WIN32)||defined(__linux__)
 if(!out||!names||words<5)return -1;
 uint32_t cap=words/5;if(cap>64)cap=64;
 if(namebytes<256*cap)return -1;
 memset(names,0,256*cap);
 graphics_t list[64]={{0}};int n=graphics(list,cap,names);if(n>=0)memcpy(out,list,(size_t)n*sizeof *list);return n;
#else
 (void)out;(void)words;(void)names;(void)namebytes;return -1;
#endif
}
