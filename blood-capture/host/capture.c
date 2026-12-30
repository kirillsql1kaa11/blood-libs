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

static uint32_t verify(HWND w,capture_extent *size) {
    DWORD pid=0, affinity=0;
    RECT r;
    if (!w || !size || !IsWindow(w) || GetAncestor(w,GA_ROOT)!=w ||
        GetWindowThreadProcessId(w,&pid)!=GetCurrentThreadId() || pid!=GetCurrentProcessId() ||
        GetForegroundWindow()!=w || !IsWindowVisible(w) || IsIconic(w)) return 2;
    /* Fail closed: an unreadable display-affinity policy is not permission. */
    if (!GetWindowDisplayAffinity(w,&affinity) || affinity!=WDA_NONE) return 4;
    if (!GetClientRect(w,&r) || r.right<=r.left || r.bottom<=r.top) return 5;
    size->width=(uint32_t)(r.right-r.left);size->height=(uint32_t)(r.bottom-r.top);
    return 0;
}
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

uint32_t blood_capture_once(uint64_t owner,uint32_t x,uint32_t y,uint32_t w,uint32_t h,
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
    return render(window,x,y,w,h,rgba);
}
#else
uint32_t blood_capture_extent(uint64_t hwnd,capture_extent *s) {(void)hwnd;(void)s;return 1;}
uint32_t blood_capture_once(uint64_t hwnd,uint32_t x,uint32_t y,uint32_t w,uint32_t h,uint32_t ew,uint32_t eh,uint8_t *b,uint64_t n) {
    (void)hwnd;(void)x;(void)y;(void)w;(void)h;(void)ew;(void)eh;(void)b;(void)n;return 1;
}
#endif
