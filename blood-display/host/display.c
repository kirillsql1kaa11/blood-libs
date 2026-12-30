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
 s->count++;return TRUE;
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
