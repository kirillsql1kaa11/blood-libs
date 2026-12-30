/* A dedicated, one-shot, user-operated preview of synthetic app content.
 * No screen/device/window DC reads, no foreign windows, no persistent capture. */
#include <stdint.h>
#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0601
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <windowsx.h>
#include <wchar.h>

static const WCHAR preview_class[] = L"BloodWorkbench.OwnCapturePreview.v1";

static BOOL is_own_foreground(HWND w) {
    DWORD pid=0;
    return w && IsWindow(w) && GetAncestor(w,GA_ROOT)==w &&
           GetWindowThreadProcessId(w,&pid)==GetCurrentThreadId() &&
           pid==GetCurrentProcessId() && GetForegroundWindow()==w &&
           IsWindowVisible(w) && !IsIconic(w) && IsWindowEnabled(w);
}

static void fill(HDC dc,RECT r,COLORREF color) {
    HBRUSH b=CreateSolidBrush(color);
    if(b) {FillRect(dc,&r,b);DeleteObject(b);}
}
static void txt(HDC dc,LONG x,LONG y,const WCHAR *s,COLORREF color) {
    SetTextColor(dc,color);
    TextOutW(dc,x,y,s,(int)wcslen(s));
}
static RECT capture_button(RECT r) {RECT a={r.right-314,r.bottom-62,r.right-160,r.bottom-20}; return a;}
static RECT cancel_button(RECT r) {RECT a={r.right-146,r.bottom-62,r.right-20,r.bottom-20}; return a;}

static void paint(HWND window,HDC dc) {
    RECT r;
    if(!GetClientRect(window,&r)) return;
    COLORREF bg=RGB(19,21,28), red=RGB(230,44,74), text=RGB(239,241,247),
             faint=RGB(158,164,179), surface=RGB(35,38,48);
    HFONT font=(HFONT)GetStockObject(DEFAULT_GUI_FONT);
    HGDIOBJ prev=SelectObject(dc,font);
    SetBkMode(dc,TRANSPARENT);
    fill(dc,r,bg);fill(dc,(RECT){0,0,6,r.bottom},red);
    txt(dc,24,24,L"BLOOD WORKBENCH   /   CAPTURE PREVIEW",text);
    txt(dc,24,52,L"Only the generated contents of this window will be saved.",faint);
    txt(dc,24,72,L"No other window, desktop, clipboard, or file will be read.",faint);
    LONG y1=112, y2=r.bottom-94, x1=24, x2=r.right-24;
    if(y2>y1 && x2>x1) {
        fill(dc,(RECT){x1,y1,x2,y2},surface);
        txt(dc,x1+14,y1+12,L"SYNTHETIC SCENE / WM_PRINTCLIENT",faint);
        LONG top=y1+48, base=y2-18, usable=base-top;
        if(usable>20 && x2-x1>160) {
            COLORREF colors[4]={RGB(72,88,130),RGB(101,116,150),RGB(160,104,151),red};
            for(int i=0;i<4;i++) {
                LONG x=x1+20+(x2-x1-40)*i/4;
                LONG w=(x2-x1-40)/5;
                LONG h=usable*(i+2)/5;
                fill(dc,(RECT){x,base-h,x+w,base},colors[i]);
            }
        }
    }
    RECT a=capture_button(r),b=cancel_button(r);
    fill(dc,a,red);fill(dc,b,surface);
    txt(dc,a.left+16,a.top+12,L"Capture (Enter)",text);
    txt(dc,b.left+16,b.top+12,L"Cancel (Esc)",text);
    if(prev && prev!=HGDI_ERROR)SelectObject(dc,prev);
}
static void choose(HWND w) {
    if(is_own_foreground(w)) SetWindowLongPtrW(w,GWLP_USERDATA,1);
}
static LRESULT CALLBACK preview_proc(HWND w,UINT msg,WPARAM wp,LPARAM lp) {
    switch(msg) {
    case WM_ERASEBKGND:return 1;
    case WM_PAINT:{
        PAINTSTRUCT ps;HDC dc=BeginPaint(w,&ps);
        if(dc)paint(w,dc);
        EndPaint(w,&ps);return 0;
    }
    case WM_PRINTCLIENT:
        if (wp)paint(w,(HDC)wp);
        return 0;
    case WM_LBUTTONUP:{
        RECT r;POINT p={GET_X_LPARAM(lp),GET_Y_LPARAM(lp)};
        if(GetClientRect(w,&r)){
            RECT a=capture_button(r),b=cancel_button(r);
            if(PtInRect(&a,p))choose(w);
            else if(PtInRect(&b,p))DestroyWindow(w);
        }
        return 0;
    }
    case WM_KEYDOWN:
        if(wp==VK_ESCAPE){DestroyWindow(w);return 0;}
        if(wp==VK_RETURN){if(!(lp&(1L<<30)))choose(w);return 0;}
        break;
    case WM_CLOSE:DestroyWindow(w);return 0;
    case WM_DESTROY:{
        /* Owner was enabled at entry; restore that state, never force focus
         * if a different application has become the foreground. */
        HWND owner=GetWindow(w,GW_OWNER);
        if(owner && IsWindow(owner)) {
            BOOL foreground=GetForegroundWindow()==w;
            EnableWindow(owner,TRUE);
            if(foreground && IsWindowVisible(owner) && !IsIconic(owner))SetActiveWindow(owner);
        }
        return 0;
    }
    }
    return DefWindowProcW(w,msg,wp,lp);
}

uint64_t workbench_capture_preview_open(uint64_t owner_value) {
    HWND owner=(HWND)(uintptr_t)owner_value;
    if(!is_own_foreground(owner))return 0;
    HINSTANCE inst=GetModuleHandleW(NULL);
    WNDCLASSW cls={0};
    cls.hInstance=inst;cls.lpfnWndProc=preview_proc;cls.lpszClassName=preview_class;
    cls.hCursor=LoadCursorW(NULL,MAKEINTRESOURCEW(32512));
    if(!RegisterClassW(&cls)) {
        WNDCLASSW found={0};
        if(GetLastError()!=ERROR_CLASS_ALREADY_EXISTS ||
           !GetClassInfoW(inst,preview_class,&found) ||
           found.lpfnWndProc!=preview_proc)return 0;
    }
    RECT frame={0,0,660,432},own;
    DWORD style=WS_POPUP|WS_CAPTION|WS_SYSMENU;
    DWORD ex=WS_EX_DLGMODALFRAME;
    if(!AdjustWindowRectEx(&frame,style,FALSE,ex) || !GetWindowRect(owner,&own))return 0;
    int w=frame.right-frame.left,h=frame.bottom-frame.top;
    int x=own.left+(own.right-own.left-w)/2,y=own.top+(own.bottom-own.top-h)/2;
    /* Keep controls onscreen if the owner's window is near a monitor edge. */
    MONITORINFO mon={0};mon.cbSize=sizeof(mon);
    HMONITOR display=MonitorFromWindow(owner,MONITOR_DEFAULTTONEAREST);
    if(display && GetMonitorInfoW(display,&mon)) {
        if(w>mon.rcWork.right-mon.rcWork.left || h>mon.rcWork.bottom-mon.rcWork.top)return 0;
        if(x<mon.rcWork.left)x=mon.rcWork.left;
        if(y<mon.rcWork.top)y=mon.rcWork.top;
        if(x>mon.rcWork.right-w)x=mon.rcWork.right-w;
        if(y>mon.rcWork.bottom-h)y=mon.rcWork.bottom-h;
    }
    HWND preview=CreateWindowExW(ex,preview_class,L"Blood Workbench | Capture your own preview",
        style,x,y,w,h,owner,NULL,inst,NULL);
    if(!preview)return 0;
    EnableWindow(owner,FALSE);
    ShowWindow(preview,SW_SHOW);
    if(!UpdateWindow(preview) || !is_own_foreground(preview)) {DestroyWindow(preview);return 0;}
    SetFocus(preview);
    MSG message;
    while(IsWindow(preview) && GetWindowLongPtrW(preview,GWLP_USERDATA)!=1) {
        int got=GetMessageW(&message,NULL,0,0);
        if(got<=0) {
            if(IsWindow(preview))DestroyWindow(preview);
            if(got==0)PostQuitMessage((int)message.wParam);
            return 0;
        }
        TranslateMessage(&message);DispatchMessageW(&message);
    }
    if(!is_own_foreground(preview)) {
        if(IsWindow(preview))DestroyWindow(preview);
        return 0;
    }
    return (uint64_t)(uintptr_t)preview;
}
void workbench_capture_preview_close(uint64_t preview_value) {
    HWND w=(HWND)(uintptr_t)preview_value;DWORD pid=0;
    if(!w||!IsWindow(w)||GetWindowThreadProcessId(w,&pid)!=GetCurrentThreadId()||
        pid!=GetCurrentProcessId())return;
    if((WNDPROC)GetWindowLongPtrW(w,GWLP_WNDPROC)==preview_proc)DestroyWindow(w);
}
#else
uint64_t workbench_capture_preview_open(uint64_t owner_value){(void)owner_value;return 0;}
void workbench_capture_preview_close(uint64_t preview_value){(void)preview_value;}
#endif
