/* One-shot, affirmative, own-window rendering only. Never read a desktop/window DC. */
#include <stdint.h>
#include <stddef.h>
typedef struct { uint32_t width,height; } capture_extent;
#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0601
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wchar.h>
#include <stdio.h>
#include <string.h>

/* Only this interaction's own auxiliary window may stand in for foreground during review. */
static _Thread_local int capture_modal;
static uint32_t verify_phase(HWND w,HWND auxiliary,capture_extent *size) {
    DWORD pid=0, affinity=0;
    RECT r;
    if (!w || !size || !IsWindow(w) || GetAncestor(w,GA_ROOT)!=w ||
        GetWindowThreadProcessId(w,&pid)!=GetCurrentThreadId() || pid!=GetCurrentProcessId() ||
        (GetForegroundWindow()!=w && !(auxiliary && GetForegroundWindow()==auxiliary && IsWindow(auxiliary) &&
          GetWindow(auxiliary,GW_OWNER)==w && GetWindowThreadProcessId(auxiliary,NULL)==GetCurrentThreadId())) || !IsWindowVisible(w) || IsIconic(w)) return 2;
    /* Fail closed: an unreadable display-affinity policy is not permission. */
    if (!GetWindowDisplayAffinity(w,&affinity) || affinity!=WDA_NONE) return 4;
    if (!GetClientRect(w,&r) || r.right<=r.left || r.bottom<=r.top) return 5;
    size->width=(uint32_t)(r.right-r.left);size->height=(uint32_t)(r.bottom-r.top);
    return 0;
}
static uint32_t verify(HWND w,capture_extent *size){return verify_phase(w,NULL,size);}
uint32_t blood_capture_extent(uint64_t owner,capture_extent *size) {
    return verify((HWND)(uintptr_t)owner,size);
}

static uint32_t render(HWND window,uint32_t x,uint32_t y,uint32_t width,uint32_t height,uint8_t *rgba) {
    uint32_t result=8,changed=0;
    size_t i,pixels=(size_t)width*height;
    BITMAPINFO info={0};
    uint8_t *mem=NULL;
    HDC dc=CreateCompatibleDC(NULL); /* in-memory target only */
    HGDIOBJ old=NULL;
    HBITMAP image=NULL;
    if (!dc) return result;
    info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
    info.bmiHeader.biWidth=(LONG)width;info.bmiHeader.biHeight=-(LONG)height;
    info.bmiHeader.biPlanes=1;info.bmiHeader.biBitCount=32;info.bmiHeader.biCompression=BI_RGB;
    image=CreateDIBSection(dc,&info,DIB_RGB_COLORS,(void**)&mem,NULL,0);
    if (!image || !mem) goto end;
    old=SelectObject(dc,image);
    if (!old || old==HGDI_ERROR || !SetViewportOrgEx(dc,-(int)x,-(int)y,NULL)) goto end;
    if (IntersectClipRect(dc,(int)x,(int)y,(int)(x+width),(int)(y+height))==ERROR) goto end;
    /* The alpha sentinel distinguishes an absent WM_PRINTCLIENT implementation from a black render.
       A window must paint the entire requested region. Never return unpainted memory as an image. */
    memset(mem,0xA7,pixels*4);
    (void)SendMessageW(window,WM_PRINTCLIENT,(WPARAM)dc,PRF_CLIENT|PRF_CHECKVISIBLE);
    if (!GdiFlush()) goto end;
    for (i=0;i<pixels;i++) {
        const uint8_t *p=mem+i*4;
        if (p[0]!=0xA7 || p[1]!=0xA7 || p[2]!=0xA7 || p[3]!=0xA7) changed++;
    }
    if (changed!=pixels) { result=7;goto end; }
    for (i=0;i<pixels;i++) {const uint8_t *p=mem+i*4;rgba[i*4]=p[2];rgba[i*4+1]=p[1];rgba[i*4+2]=p[0];rgba[i*4+3]=255;}
    result=0;
end:
    if(old && old!=HGDI_ERROR)SelectObject(dc,old);
    if(image)DeleteObject(image);
    DeleteDC(dc);
    return result;
}

static uint32_t render_rechecked(HWND window,uint32_t x,uint32_t y,uint32_t w,uint32_t h,capture_extent before,uint8_t *rgba){
    uint32_t result=render(window,x,y,w,h,rgba);if(result)return result;
    /* WM_PRINTCLIENT runs arbitrary app UI code synchronously. Do not deliver if that changed consent scope. */
    capture_extent now={0};result=verify(window,&now);
    if(!result && (now.width!=before.width || now.height!=before.height))result=5;
    if(result)SecureZeroMemory(rgba,(size_t)w*h*4);
    return result;
}
static uint32_t shot_impl(uint64_t owner,uint32_t x,uint32_t y,uint32_t w,uint32_t h,
                            uint32_t expect_w,uint32_t expect_h,uint8_t *rgba,uint64_t n) {
    HWND window=(HWND)(uintptr_t)owner;
    wchar_t prompt[320];
    capture_extent box={0},after={0};
    uint32_t result=verify(window,&box);
    uint64_t count=(uint64_t)w*h;
    if (result) return result;
    if (!w||!h||!rgba||box.width!=expect_w||box.height!=expect_h||
        x>box.width||y>box.height||w>box.width-x||h>box.height-y) return 5;
    if (count>16777216u || n!=count*4) return 6;
    if (swprintf(prompt,sizeof(prompt)/sizeof(prompt[0]),
        L"Allow ONE snapshot of this application's visible window?\n\n"
        L"Client region: %u × %u at (%u, %u).\n"
        L"The image will be returned to this application. No other windows or desktop will be read.",
        (unsigned)w,(unsigned)h,(unsigned)x,(unsigned)y)<0) return 8;
    if (MessageBoxW(window,prompt,L"Blood Capture · Confirm snapshot",MB_YESNO|MB_DEFBUTTON2|MB_ICONQUESTION)!=IDYES) return 3;
    result=verify(window,&after);
    if (result) return result;
    if (after.width!=box.width || after.height!=box.height) return 5;
    return render_rechecked(window,x,y,w,h,after,rgba);
}
uint32_t blood_capture_once(uint64_t owner,uint32_t x,uint32_t y,uint32_t w,uint32_t h,uint32_t ew,uint32_t eh,uint8_t *rgba,uint64_t n){
    if(capture_modal)return 3;capture_modal=1;uint32_t rc=shot_impl(owner,x,y,w,h,ew,eh,rgba,n);capture_modal=0;return rc;
}
#else
uint32_t blood_capture_extent(uint64_t hwnd,capture_extent *s) {(void)hwnd;(void)s;return 1;}
uint32_t blood_capture_once(uint64_t hwnd,uint32_t x,uint32_t y,uint32_t w,uint32_t h,uint32_t ew,uint32_t eh,uint8_t *b,uint64_t n) {
    (void)hwnd;(void)x;(void)y;(void)w;(void)h;(void)ew;(void)eh;(void)b;(void)n;return 1;
}
#endif

/* Interactive v2: the selection surface is an owned, tinted overlay over THIS
 * client only. It never contains or reads a desktop bitmap. A separate bounded
 * preview displays the one approved image. Both modal steps default to discard. */
typedef struct {uint32_t x,y,width,height;} capture_region;
#ifdef _WIN32
#include <windowsx.h>
typedef struct {
 HWND owner,window;capture_extent size;POINT origin,from,to;
 int preview,drag,done,result;const uint8_t *thumb;int tw,th;capture_region region;
} picker_t;
static LONG bounded(LONG v,LONG upper){return v<0?0:v>upper?upper:v;}
static capture_region drag_rect(POINT a,POINT b,capture_extent size){
 a.x=bounded(a.x,(LONG)size.width);a.y=bounded(a.y,(LONG)size.height);
 b.x=bounded(b.x,(LONG)size.width);b.y=bounded(b.y,(LONG)size.height);
 LONG x=a.x<b.x?a.x:b.x,y=a.y<b.y?a.y:b.y;
 return (capture_region){(uint32_t)x,(uint32_t)y,(uint32_t)(a.x+b.x-2*x),(uint32_t)(a.y+b.y-2*y)};
}
static uint32_t check_interaction(picker_t *p){
 capture_extent now={0};uint32_t r=verify_phase(p->owner,p->preview?p->window:NULL,&now);if(r)return r;
 if(now.width!=p->size.width||now.height!=p->size.height)return 5;
 POINT origin={0,0};if(!p->preview&&(!ClientToScreen(p->owner,&origin)||origin.x!=p->origin.x||origin.y!=p->origin.y))return 5;
 return 0;
}
static LRESULT CALLBACK pick_proc(HWND w,UINT msg,WPARAM wp,LPARAM lp){
 picker_t *p=(picker_t*)GetWindowLongPtrW(w,GWLP_USERDATA);
 if(msg==WM_NCCREATE){p=(picker_t*)((CREATESTRUCTW*)lp)->lpCreateParams;SetWindowLongPtrW(w,GWLP_USERDATA,(LONG_PTR)p);}
 if(!p)return DefWindowProcW(w,msg,wp,lp);
 switch(msg){
 case WM_CLOSE:case WM_CANCELMODE:p->done=1;return 0;
 case WM_NCDESTROY:p->done=1;SetWindowLongPtrW(w,GWLP_USERDATA,0);return DefWindowProcW(w,msg,wp,lp);
 case WM_ACTIVATE:if(p->preview && LOWORD(wp)==WA_INACTIVE)p->done=1;return 0;
 case WM_CAPTURECHANGED:if(p->drag && !p->done){p->done=1;}return 0;
 case WM_LBUTTONDOWN:
  if(!p->preview){p->from.x=GET_X_LPARAM(lp);p->from.y=GET_Y_LPARAM(lp);p->to=p->from;p->drag=1;SetCapture(w);InvalidateRect(w,NULL,FALSE);}return 0;
 case WM_MOUSEMOVE:
  if(p->drag){p->to.x=GET_X_LPARAM(lp);p->to.y=GET_Y_LPARAM(lp);InvalidateRect(w,NULL,FALSE);}return 0;
 case WM_LBUTTONUP:
  if(p->drag){p->to.x=GET_X_LPARAM(lp);p->to.y=GET_Y_LPARAM(lp);p->region=drag_rect(p->from,p->to,p->size);
   p->result=p->region.width&&p->region.height&&!check_interaction(p);p->done=1;p->drag=0;ReleaseCapture();}return 0;
 case WM_COMMAND:if(p->preview && HIWORD(wp)==BN_CLICKED && (LOWORD(wp)==1||LOWORD(wp)==3)){p->result=LOWORD(wp)==3 && !check_interaction(p);p->done=1;return 0;}break;
 case WM_PAINT:{
  PAINTSTRUCT ps;HDC dc=BeginPaint(w,&ps);RECT r;GetClientRect(w,&r);FillRect(dc,&r,(HBRUSH)GetStockObject(BLACK_BRUSH));
  SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(255,255,255));
  if(!p->preview){
   const wchar_t *s=L"Drag to select part of this window.  Esc: cancel";TextOutW(dc,8,8,s,(int)wcslen(s));
   if(p->drag){capture_region c=drag_rect(p->from,p->to,p->size);RECT box={(LONG)c.x,(LONG)c.y,(LONG)(c.x+c.width),(LONG)(c.y+c.height)};FrameRect(dc,&box,(HBRUSH)GetStockObject(WHITE_BRUSH));}
  }else if(p->thumb){
   BITMAPINFO b={0};b.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);b.bmiHeader.biPlanes=1;b.bmiHeader.biBitCount=32;
   b.bmiHeader.biWidth=p->tw;b.bmiHeader.biHeight=-p->th;b.bmiHeader.biCompression=BI_RGB;
   int aw=r.right-16,ah=r.bottom-56;if(aw>0&&ah>0){int dw=aw,dh=(int)((int64_t)aw*p->th/p->tw);
    if(dh>ah){dh=ah;dw=(int)((int64_t)dh*p->tw/p->th);}if(dw>0&&dh>0)
     StretchDIBits(dc,(r.right-dw)/2,8+(ah-dh)/2,dw,dh,0,0,p->tw,p->th,p->thumb,&b,DIB_RGB_COLORS,SRCCOPY);}
  }EndPaint(w,&ps);return 0;}
 }return DefWindowProcW(w,msg,wp,lp);
}
static int reg_picker(HINSTANCE inst,const wchar_t *name){
 WNDCLASSW c={0};c.hInstance=inst;c.lpszClassName=name;c.lpfnWndProc=pick_proc;c.hCursor=LoadCursorW(NULL,(LPCWSTR)IDC_CROSS);
 if(RegisterClassW(&c))return 1;
 WNDCLASSW existing;return GetLastError()==ERROR_CLASS_ALREADY_EXISTS&&GetClassInfoW(inst,name,&existing)&&existing.lpfnWndProc==pick_proc;
}
static void modal_pump(picker_t *p){
 while(!p->done){
  HWND f=GetForegroundWindow();RECT r;
  if(!IsWindow(p->owner)||!IsWindowVisible(p->owner)||IsIconic(p->owner)||
     (f!=p->owner&&f!=p->window)||!GetClientRect(p->owner,&r)||r.right!=(LONG)p->size.width||r.bottom!=(LONG)p->size.height)break;
  POINT current={0,0};if(!p->preview&&(!ClientToScreen(p->owner,&current)||current.x!=p->origin.x||current.y!=p->origin.y))break;
  DWORD wait=MsgWaitForMultipleObjectsEx(0,NULL,100,QS_ALLINPUT,MWMO_INPUTAVAILABLE);if(wait==WAIT_FAILED)break;
  MSG m;while(!p->done&&PeekMessageW(&m,NULL,0,0,PM_REMOVE)){
   if(m.message==WM_QUIT){PostQuitMessage((int)m.wParam);p->done=1;break;}
   if(m.message==WM_KEYDOWN && m.wParam==VK_ESCAPE){p->done=1;break;}
   if(!p->preview && m.message>=WM_KEYFIRST && m.message<=WM_KEYLAST)continue;
   if(p->preview && IsDialogMessageW(p->window,&m))continue;
   TranslateMessage(&m);DispatchMessageW(&m);
  }
 }
 if(p->result&&check_interaction(p))p->result=0;
 if(GetCapture()==p->window)ReleaseCapture();
 if(IsWindow(p->window))DestroyWindow(p->window);
}
static uint32_t pick_impl(uint64_t owner,uint32_t expect_w,uint32_t expect_h,capture_region *out){
 picker_t p={0};p.owner=(HWND)(uintptr_t)owner;uint32_t rc=verify(p.owner,&p.size);if(rc)return rc;
 if(!out||expect_w!=p.size.width||expect_h!=p.size.height||expect_w>32767||expect_h>32767)return 5;
 HINSTANCE inst=GetModuleHandleW(NULL);const wchar_t *name=L"BloodCaptureRegionPickerV2";if(!reg_picker(inst,name)||!ClientToScreen(p.owner,&p.origin))return 8;
 p.window=CreateWindowExW(WS_EX_LAYERED|WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW,name,L"Select region",WS_POPUP,p.origin.x,p.origin.y,
  (int)expect_w,(int)expect_h,p.owner,NULL,inst,&p);if(!p.window)return 8;
 if(!SetLayeredWindowAttributes(p.window,0,110,LWA_ALPHA)){DestroyWindow(p.window);return 8;}
 ShowWindow(p.window,SW_SHOWNOACTIVATE);UpdateWindow(p.window);modal_pump(&p);
 if(!p.result)return 3;
 capture_extent now;rc=verify(p.owner,&now);if(rc)return rc;
 if(now.width!=expect_w||now.height!=expect_h)return 5;
 *out=p.region;return 0;
}
static uint32_t review_impl(uint64_t owner,const uint8_t *rgba,uint32_t w,uint32_t h,uint64_t len){
 picker_t p={0};p.preview=1;p.owner=(HWND)(uintptr_t)owner;uint32_t rc=verify(p.owner,&p.size);if(rc)return rc;
 if(!rgba||!w||!h||(uint64_t)w*h>16777216u||(uint64_t)w*h*4!=len)return 5;
 p.tw=(int)(w<640?w:640);p.th=(int)((uint64_t)h*p.tw/w);if(p.th>400){p.th=400;p.tw=(int)((uint64_t)w*p.th/h);}if(!p.tw)p.tw=1;if(!p.th)p.th=1;
 uint8_t *thumb=malloc((size_t)p.tw*p.th*4);if(!thumb)return 8;p.thumb=thumb;
 for(int y=0;y<p.th;y++)for(int x=0;x<p.tw;x++){size_t i=(size_t)(y*p.tw+x)*4,j=(size_t)(((uint64_t)y*h/p.th*w)+((uint64_t)x*w/p.tw))*4;
  thumb[i]=rgba[j+2];thumb[i+1]=rgba[j+1];thumb[i+2]=rgba[j];thumb[i+3]=255;}
 HINSTANCE inst=GetModuleHandleW(NULL);const wchar_t *name=L"BloodCaptureReviewV2";
 if(!reg_picker(inst,name)){free(thumb);return 8;}
 MONITORINFO mi={0};mi.cbSize=sizeof mi;
 if(!GetMonitorInfoW(MonitorFromWindow(p.owner,MONITOR_DEFAULTTONEAREST),&mi)){free(thumb);return 8;}
 int ww=(int)(mi.rcWork.right-mi.rcWork.left),wh=(int)(mi.rcWork.bottom-mi.rcWork.top);if(ww>688)ww=688;if(wh>510)wh=510;
 if(ww<250||wh<130){free(thumb);return 5;}
 int ox=mi.rcWork.left+(int)(mi.rcWork.right-mi.rcWork.left-ww)/2,oy=mi.rcWork.top+(int)(mi.rcWork.bottom-mi.rcWork.top-wh)/2;
 p.window=CreateWindowExW(WS_EX_DLGMODALFRAME,name,L"Blood Capture | Preview",WS_CAPTION|WS_SYSMENU|WS_POPUP,ox,oy,ww,wh,p.owner,NULL,inst,&p);
 if(!p.window){free(thumb);return 8;}RECT r;GetClientRect(p.window,&r);
 HWND discard=CreateWindowExW(0,L"BUTTON",L"Discard",WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_DEFPUSHBUTTON,r.right-226,r.bottom-42,100,30,p.window,(HMENU)(uintptr_t)1,inst,NULL);
 HWND use=CreateWindowExW(0,L"BUTTON",L"Use image",WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_PUSHBUTTON,r.right-114,r.bottom-42,108,30,p.window,(HMENU)(uintptr_t)3,inst,NULL);
 if(!discard||!use){DestroyWindow(p.window);free(thumb);return 8;}
 BOOL was=IsWindowEnabled(p.owner);if(was)EnableWindow(p.owner,FALSE);
 ShowWindow(p.window,SW_SHOW);SetActiveWindow(p.window);SetFocus(discard);UpdateWindow(p.window);modal_pump(&p);
 if(was&&IsWindow(p.owner))EnableWindow(p.owner,TRUE);
 free(thumb);return p.result?0:3;
}
uint32_t blood_capture_pick(uint64_t owner,uint32_t w,uint32_t h,capture_region *out){
 if(capture_modal)return 3;capture_modal=1;uint32_t rc=pick_impl(owner,w,h,out);capture_modal=0;return rc;
}
uint32_t blood_capture_review(uint64_t owner,const uint8_t *rgba,uint32_t w,uint32_t h,uint64_t n){
 if(capture_modal)return 3;capture_modal=1;uint32_t rc=review_impl(owner,rgba,w,h,n);capture_modal=0;return rc;
}
#else
uint32_t blood_capture_pick(uint64_t owner,uint32_t w,uint32_t h,capture_region *out){(void)owner;(void)w;(void)h;(void)out;return 1;}
uint32_t blood_capture_review(uint64_t owner,const uint8_t *p,uint32_t w,uint32_t h,uint64_t n){(void)owner;(void)p;(void)w;(void)h;(void)n;return 1;}
#endif
