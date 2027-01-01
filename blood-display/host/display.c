/* One synchronous OS enumeration, caller-owned fixed-size output; no handles or screen content escape. */
#if defined(_WIN32) && (!defined(_WIN32_WINNT) || _WIN32_WINNT < 0x0603)
#undef _WIN32_WINNT
#define _WIN32_WINNT 0x0603
#endif
#include <stdint.h>
#include <string.h>
#include <limits.h>
#define RECORD 16
#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shellscalingapi.h>
#include <wchar.h>
#include <stdlib.h>
/* Stable across reordered enumeration within a desktop session, NOT a monitor serial. */
static int slot_of(const wchar_t *s){
 const wchar_t pre[]=L"\\\\.\\DISPLAY";
 if(wcsncmp(s,pre,(sizeof pre/sizeof *pre)-1))return 0;
 s+=(sizeof pre/sizeof *pre)-1;int n=0;if(!*s)return 0;
 while(*s){if(*s<L'0'||*s>L'9'||n>(INT_MAX-9)/10)return 0;n=n*10+(*s++-L'0');}return n;
}
typedef struct {int32_t *out;uint32_t count,capacity;int32_t failure;} state_t;
static BOOL CALLBACK capture_monitor(HMONITOR h,HDC dc,LPRECT clip,LPARAM data){
 (void)dc;(void)clip;state_t *s=(state_t*)data;
 if(s->count>=s->capacity){s->failure=-3;return FALSE;}
 MONITORINFOEXW mi;memset(&mi,0,sizeof mi);mi.cbSize=sizeof mi;
 if(!GetMonitorInfoW(h,(MONITORINFO*)&mi)){s->failure=-2;return FALSE;}
 int32_t *r=s->out+(size_t)s->count*RECORD;memset(r,0,sizeof(*r)*RECORD);
 r[0]=mi.rcMonitor.left;r[1]=mi.rcMonitor.top;r[2]=mi.rcMonitor.right;r[3]=mi.rcMonitor.bottom;
 r[4]=mi.rcWork.left;r[5]=mi.rcWork.top;r[6]=mi.rcWork.right;r[7]=mi.rcWork.bottom;r[8]=(mi.dwFlags&MONITORINFOF_PRIMARY)!=0;
 DEVMODEW mode;memset(&mode,0,sizeof mode);mode.dmSize=sizeof mode;r[12]=-1;
 if(EnumDisplaySettingsW(mi.szDevice,ENUM_CURRENT_SETTINGS,&mode)){
  if((mode.dmFields&DM_PELSWIDTH)&&mode.dmPelsWidth<=INT32_MAX)r[9]=(int32_t)mode.dmPelsWidth;
  if((mode.dmFields&DM_PELSHEIGHT)&&mode.dmPelsHeight<=INT32_MAX)r[10]=(int32_t)mode.dmPelsHeight;
  if((mode.dmFields&DM_DISPLAYFREQUENCY)&&mode.dmDisplayFrequency>1&&mode.dmDisplayFrequency<=INT32_MAX)r[11]=(int32_t)mode.dmDisplayFrequency;
  if((mode.dmFields&DM_DISPLAYORIENTATION)&&mode.dmDisplayOrientation<=DMDO_270)r[12]=(int32_t)mode.dmDisplayOrientation*90;
  if((mode.dmFields&DM_BITSPERPEL)&&mode.dmBitsPerPel<=INT32_MAX)r[13]=(int32_t)mode.dmBitsPerPel;
 }
 DEVICE_SCALE_FACTOR scale;if(SUCCEEDED(GetScaleFactorForMonitor(h,&scale))&&scale>0&&scale<=1000)r[14]=(int32_t)scale;
 r[15]=slot_of(mi.szDevice);s->count++;return TRUE;
}
#endif
/* >=0 records; -1 unsupported OS, -2 failed/hot-plug, -3 insufficient output. */
int32_t blood_display_read(int32_t *out,uint32_t words){
#if defined(_WIN32)
 if(!out||words<RECORD)return -3;
 state_t s={out,0,words/RECORD,0};
 if(!EnumDisplayMonitors(NULL,NULL,capture_monitor,(LPARAM)&s))return s.failure?s.failure:-2;
 return s.failure?s.failure:(int32_t)s.count;
#else
 (void)out;(void)words;return -1;
#endif
}

#if defined(_WIN32)
typedef struct {int slot;HMONITOR h;MONITORINFOEXW mi;} lookup_t;
static BOOL CALLBACK find_slot(HMONITOR h,HDC dc,LPRECT clip,LPARAM data){
 (void)dc;(void)clip;lookup_t *q=(lookup_t*)data;MONITORINFOEXW mi={0};mi.cbSize=sizeof mi;
 if(!GetMonitorInfoW(h,(MONITORINFO*)&mi))return TRUE;
 if(slot_of(mi.szDevice)==q->slot){q->h=h;q->mi=mi;return FALSE;}return TRUE;
}
static int lookup(int slot,lookup_t *q){memset(q,0,sizeof *q);q->slot=slot;if(slot<=0)return 0;EnumDisplayMonitors(NULL,NULL,find_slot,(LPARAM)q);return q->h!=NULL;}
/* Mixed-DPI coordinates are unambiguous in per-monitor-aware contexts. Never set process or thread awareness. */
static int owned(HWND w){
 if(!w||!IsWindow(w)||GetAncestor(w,GA_ROOT)!=w||!IsWindowVisible(w)||IsIconic(w)||IsZoomed(w))return -4;
 DWORD pid=0;if(GetWindowThreadProcessId(w,&pid)!=GetCurrentThreadId()||pid!=GetCurrentProcessId())return -4;
 HMODULE u=GetModuleHandleW(L"user32.dll");
 typedef HANDLE(WINAPI *thread_ctx)(void);typedef int(WINAPI *aware)(HANDLE);typedef HANDLE(WINAPI *window_ctx)(HWND);
 thread_ctx t=(thread_ctx)(uintptr_t)GetProcAddress(u,"GetThreadDpiAwarenessContext");aware a=(aware)(uintptr_t)GetProcAddress(u,"GetAwarenessFromDpiAwarenessContext");
 window_ctx win=(window_ctx)(uintptr_t)GetProcAddress(u,"GetWindowDpiAwarenessContext");
 if(!t||!a||!win||a(t())!=2||a(win(w))!=2)return -5;
 return 0;
}
static void color_config(const wchar_t *source,uint32_t *o){
 for(int pass=0;pass<3;pass++){
 UINT32 np=0,nm=0;if(GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS,&np,&nm)!=ERROR_SUCCESS||!np||np>512||!nm||nm>2048)return;
 DISPLAYCONFIG_PATH_INFO *paths=calloc(np,sizeof *paths);DISPLAYCONFIG_MODE_INFO *modes=calloc(nm,sizeof *modes);if(!paths||!modes){free(paths);free(modes);return;}
 LONG ret=QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS,&np,paths,&nm,modes,NULL);free(modes);if(ret!=ERROR_SUCCESS){free(paths);if(ret==ERROR_INSUFFICIENT_BUFFER)continue;return;}
 int index=-1;for(UINT32 i=0;i<np;i++){DISPLAYCONFIG_SOURCE_DEVICE_NAME name={0};name.header.size=sizeof name;name.header.type=DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME;
  name.header.adapterId=paths[i].sourceInfo.adapterId;name.header.id=paths[i].sourceInfo.id;
  if(DisplayConfigGetDeviceInfo(&name.header)==ERROR_SUCCESS&&!wcscmp(source,name.viewGdiDeviceName)){
   if(index>=0){index=-1;break;}index=(int)i;
  }}
 if(index>=0){DISPLAYCONFIG_PATH_TARGET_INFO target=paths[index].targetInfo;
  if(target.refreshRate.Numerator&&target.refreshRate.Denominator){o[0]=target.refreshRate.Numerator;o[1]=target.refreshRate.Denominator;}
  /* Exact documented GET_ADVANCED_COLOR_INFO_2 ABI (24H2). Old SDK/OS remains usable.
     Do not treat earlier 'advanced color' or 10-bit color as proof of HDR. */
  struct {DISPLAYCONFIG_DEVICE_INFO_HEADER header;UINT32 flags,encoding,bits,active_mode;} hdr={0};
  hdr.header.type=(DISPLAYCONFIG_DEVICE_INFO_TYPE)15;hdr.header.size=sizeof hdr;hdr.header.adapterId=target.adapterId;hdr.header.id=target.id;
  if(DisplayConfigGetDeviceInfo(&hdr.header)==ERROR_SUCCESS){o[2]=1;o[3]=(hdr.flags>>4)&1u;o[4]=hdr.active_mode==2;o[5]=hdr.bits;}
  else{DISPLAYCONFIG_GET_ADVANCED_COLOR_INFO a={0};a.header.type=DISPLAYCONFIG_DEVICE_INFO_GET_ADVANCED_COLOR_INFO;a.header.size=sizeof a;a.header.adapterId=target.adapterId;a.header.id=target.id;
   if(DisplayConfigGetDeviceInfo(&a.header)==ERROR_SUCCESS)o[5]=a.bitsPerColorChannel;}
 }
 free(paths);return;
 }
}
#endif
/* Rate rational, explicit HDR support/active, bits per channel, and active ICM basename (never full path). */
int32_t blood_display_details(int32_t slot,uint32_t *fields,uint32_t words,uint8_t *profile,uint32_t bytes){
#if defined(_WIN32)
 if(!fields||words<7||!profile||bytes<2)return -2;
 lookup_t q;if(!lookup(slot,&q))return -6;memset(fields,0,sizeof(*fields)*7);profile[0]=0;
 color_config(q.mi.szDevice,fields);
 HDC dc=CreateDCW(L"DISPLAY",q.mi.szDevice,NULL,NULL);if(dc){wchar_t file[1024]={0};DWORD cap=1024;
  if(GetICMProfileW(dc,&cap,file)&&wmemchr(file,0,1024)){const wchar_t *last=file;
   for(const wchar_t *p=file;*p;p++)if(*p==L'\\'||*p==L'/')last=p+1;
   int n=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,last,-1,(LPSTR)profile,(int)bytes,NULL,NULL);if(n>1)fields[6]=(uint32_t)(n-1);
  }DeleteDC(dc);}
 return 0;
#else
 (void)slot;(void)fields;(void)words;(void)profile;(void)bytes;return -1;
#endif
}
/* op=0 read explicit caller-owned restored top-level HWND; op=1 apply an already reviewed rectangle.
 * Caller and HWND must use per-monitor DPI, and topology must still match at the point of mutation. */
int32_t blood_display_window(uint64_t handle,uint32_t op,int32_t *a,uint32_t words){
#if defined(_WIN32)
 if(!a||words<11)return -2;HWND w=(HWND)(uintptr_t)handle;int rc=owned(w);if(rc)return rc;
 if(!op){MONITORINFOEXW m={0};m.cbSize=sizeof m;RECT r;
  if(!GetWindowRect(w,&r)||!GetMonitorInfoW(MonitorFromWindow(w,MONITOR_DEFAULTTONEAREST),(MONITORINFO*)&m))return -2;
  a[0]=slot_of(m.szDevice);a[1]=r.left;a[2]=r.top;a[3]=r.right;a[4]=r.bottom;return a[0]>0?0:-6;
 }
 if(op!=1)return -2;lookup_t q;if(!lookup(a[0],&q))return -6;DEVICE_SCALE_FACTOR scale=0;
 RECT work=q.mi.rcWork;if(work.left!=a[5]||work.top!=a[6]||work.right!=a[7]||work.bottom!=a[8]||
  FAILED(GetScaleFactorForMonitor(q.h,&scale))||(int)scale!=a[9])return -6;
 int64_t width=(int64_t)a[3]-a[1],height=(int64_t)a[4]-a[2];
 if(width<1||width>INT_MAX||height<1||height>INT_MAX||a[1]<work.left||a[2]<work.top||a[3]>work.right||a[4]>work.bottom)return -2;
 if(!SetWindowPos(w,NULL,a[1],a[2],(int)width,(int)height,SWP_NOACTIVATE|SWP_NOZORDER|SWP_NOOWNERZORDER))return -2;
 /* The app's own size constraints may override the proposal. Return what happened. */
 RECT actual;if(!GetWindowRect(w,&actual))return -2;a[1]=actual.left;a[2]=actual.top;a[3]=actual.right;a[4]=actual.bottom;return 0;
#else
 (void)handle;(void)op;(void)a;(void)words;return -1;
#endif
}
