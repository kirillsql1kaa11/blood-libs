/* Windows CI only. No desktop capture, foreign windows or configuration changes.
 * Reposition one tiny, nonactivating synthetic HWND. Restore the thread's DPI context. */
#include "../host/display.c"
#include <assert.h>
#include <stdio.h>
int main(void){
 int32_t a[11]={0};assert(blood_display_window(0,0,a,11)==-4);
 if(!GetEnvironmentVariableW(L"GITHUB_ACTIONS",NULL,0)||!GetSystemMetrics(SM_CMONITORS)){puts("Headless/non-CI: invalid window gate checked; real placement needs a desktop.");return 0;}
 typedef HANDLE(WINAPI *set_context)(HANDLE);
 set_context set=(set_context)(uintptr_t)GetProcAddress(GetModuleHandleW(L"user32.dll"),"SetThreadDpiAwarenessContext");
 if(!set){puts("No per-monitor DPI API.");return 0;}
 HANDLE old=set((HANDLE)(intptr_t)-4);if(!old){puts("No PMv2 context available.");return 0;}
 int32_t monitors[RECORD*256];int n=blood_display_read(monitors,RECORD*256);
 if(n<1){set(old);puts("No current monitor snapshot.");return 0;}
 int32_t *r=monitors;for(int i=0;i<n;i++)if(monitors[i*RECORD+8])r=monitors+i*RECORD;
 if(r[15]<=0||r[14]<=0||r[6]-r[4]<160||r[7]-r[5]<100){set(old);puts("No usable monitor for placement.");return 0;}
 HWND w=CreateWindowExW(WS_EX_TOOLWINDOW|WS_EX_NOACTIVATE,L"STATIC",L"Blood Display synthetic layout",
   WS_POPUP|WS_BORDER,r[4]+3,r[5]+3,80,50,NULL,NULL,GetModuleHandleW(NULL),NULL);
 assert(w);assert(blood_display_window((uintptr_t)w,0,a,11)==-4);
 ShowWindow(w,SW_SHOWNOACTIVATE);
 assert(blood_display_window((uintptr_t)w,0,a,11)==0&&a[0]==r[15]);
 RECT before,unchanged;assert(GetWindowRect(w,&before));
 a[1]=r[4]+11;a[2]=r[5]+9;a[3]=a[1]+100;a[4]=a[2]+58;
 a[5]=r[4];a[6]=r[5];a[7]=r[6];a[8]=r[7];a[9]=r[14]+1;
 assert(blood_display_window((uintptr_t)w,1,a,11)==-6&&GetWindowRect(w,&unchanged)&&EqualRect(&before,&unchanged));
 a[9]=r[14];assert(blood_display_window((uintptr_t)w,1,a,11)==0);
 RECT actual;assert(GetWindowRect(w,&actual)&&a[1]==actual.left&&a[2]==actual.top&&a[3]==actual.right&&a[4]==actual.bottom);
 assert(actual.left==r[4]+11&&actual.top==r[5]+9&&actual.right-actual.left==100&&actual.bottom-actual.top==58);
 DestroyWindow(w);set(old);puts("Synthetic HWND: stale DPI refused with no movement; requested own-window geometry applied and verified.");return 0;
}
