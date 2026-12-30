/* Windows-only, noninteractive. No desktop or real application pixels are read.
 * A private hidden synthetic window paints four solid squares into a memory DC.
 * The PUBLIC capture gate must reject it; testing the renderer alone requires this translation unit. */
#ifdef _WIN32
#include "../host/capture.c"
#include <assert.h>
static LRESULT CALLBACK fixture_proc(HWND window,UINT msg,WPARAM wp,LPARAM lp) {
    if(msg==WM_PRINTCLIENT) {
        HDC h=(HDC)wp;
        const COLORREF colors[4]={RGB(250,20,10),RGB(20,250,10),RGB(10,20,250),RGB(255,255,255)};
        unsigned i;
        for(i=0;i<4;i++){RECT r={(LONG)(i%2),(LONG)(i/2),(LONG)(i%2+1),(LONG)(i/2+1)};HBRUSH b=CreateSolidBrush(colors[i]);FillRect(h,&r,b);DeleteObject(b);}
        return 0;
    }
    return DefWindowProcW(window,msg,wp,lp);
}
int main(void) {
    HINSTANCE inst=GetModuleHandleW(NULL);
    WNDCLASSW cls={0};
    uint8_t bytes[16]={0};
    capture_extent box={0};
    cls.hInstance=inst;cls.lpfnWndProc=fixture_proc;cls.lpszClassName=L"BloodCaptureSyntheticOnly";
    assert(RegisterClassW(&cls));
    HWND h=CreateWindowExW(0,cls.lpszClassName,L"Synthetic",WS_OVERLAPPEDWINDOW,0,0,120,120,NULL,NULL,inst,NULL);
    assert(h && !IsWindowVisible(h));
    assert(blood_capture_extent((uintptr_t)h,&box)==2);
    assert(blood_capture_once((uintptr_t)h,0,0,2,2,2,2,bytes,16)==2);
    assert(render(h,0,0,2,2,bytes)==0);
    assert(bytes[0]==250 && bytes[1]==20 && bytes[2]==10 && bytes[3]==255);
    assert(bytes[12]==255 && bytes[15]==255);
    assert(render(h,1,0,1,2,bytes)==0);
    assert(bytes[0]==20 && bytes[1]==250 && bytes[4]==255);
    assert(render(h,2,0,1,1,bytes)==7); /* window did not draw this part */
    DestroyWindow(h);UnregisterClassW(cls.lpszClassName,inst);return 0;
}
#endif
