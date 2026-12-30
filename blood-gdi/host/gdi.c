/* Offscreen GDI only. No window creation, desktop/window DC or target access.
 * The C boundary repeats every dimension, count, offset and budget check. */
#include <stdint.h>
#include <stddef.h>

#define RECORD 11u
#define MAX_SIDE 4096u
#define MAX_OPS 1024u
#define WORK_BUDGET UINT64_C(134217728)

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <string.h>

static int validate(uint32_t w, uint32_t h, uint32_t clear,
                    const uint32_t *cmd, uint64_t count,
                    const uint16_t *text, uint64_t ntext,
                    const uint8_t *rgba, uint64_t bytes) {
    if (!w || !h || w > MAX_SIDE || h > MAX_SIDE || clear > 0xffffffu ||
        count % RECORD || count > RECORD * MAX_OPS || (!cmd && count) ||
        ntext > MAX_OPS * 1056u || (!text && ntext) ||
        !rgba || bytes != ((uint64_t)w*h*4)) return 0;
    uint64_t total = (uint64_t)w*h;
    for (uint64_t i=0; i<count; i+=RECORD) {
        const uint32_t *r=cmd+i;
        uint32_t op=r[0], x=r[1], y=r[2], x2=r[3], y2=r[4], n=r[6];
        if (x>=w || y>=h || r[5]>0xffffffu) return 0;
        uint64_t cost;
        if (op==1u) {
            if (x2>=w || y2>=h || !n || n>64) return 0;
            uint32_t dx=x>x2?x-x2:x2-x, dy=y>y2?y-y2:y2-y;
            cost=(uint64_t)(dx+2*n+1)*(dy+2*n+1);
        } else if (op>=2u && op<=5u) {
            if (x2<=x || x2>w || y2<=y || y2>h) return 0;
            if ((op==2u || op==4u) ? n!=0 : (!n || n>64)) return 0;
            cost=(uint64_t)(x2-x+2*n)*(y2-y+2*n);
        } else if (op==6u) {
            uint32_t fo=r[7], fn=r[8], so=r[9], sn=r[10];
            if (n<6 || n>256 || !fn || fn>31 || !sn || sn>1024 ||
                (uint64_t)fo+fn>=ntext || (uint64_t)so+sn>ntext || text[fo+fn]!=0) return 0;
            for (uint32_t j=0; j<fn; j++) if (text[fo+j]<32 || text[fo+j]==127) return 0;
            for (uint32_t j=0; j<sn; j++) if (text[so+j]<32 || text[so+j]==127) return 0;
            cost=(uint64_t)sn*n*n;
        } else return 0;
        if (cost>WORK_BUDGET-total) return 0;
        total+=cost;
    }
    return 1;
}

static int selected(HGDIOBJ obj) { return obj && obj!=HGDI_ERROR; }

/* A failed deselection can make DeleteObject fail. Hold one outstanding
 * owned object for the caller to reclaim after deleting the memory DC. */
static int release_owned(HGDIOBJ obj, HGDIOBJ *outstanding) {
    if (DeleteObject(obj)) { *outstanding=NULL; return 1; }
    *outstanding=obj;
    return 0;
}
static int draw_one(HDC dc, const uint32_t *r, const uint16_t *text, HGDIOBJ *outstanding) {
    int op=(int)r[0], x=(int)r[1], y=(int)r[2], x2=(int)r[3], y2=(int)r[4];
    COLORREF color=(COLORREF)r[5];
    if (op==6) {
        /* Copy font name to an aligned, terminated wchar_t buffer. */
        WCHAR name[32] = {0};
        for (uint32_t j=0; j<r[8]; j++) name[j]=(WCHAR)text[r[7]+j];
        HFONT font=CreateFontW(-(int)r[6],0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,
                              DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,
                              ANTIALIASED_QUALITY,DEFAULT_PITCH|FF_DONTCARE,name);
        if (!font) return 0;
        HGDIOBJ old=SelectObject(dc,font);
        if (!selected(old)) { release_owned(font,outstanding); return 0; }
        /* Single line, explicitly opaque RGB converted into pixels, no external resources. */
        int ok=SetBkMode(dc,TRANSPARENT)!=0 &&
               SetTextColor(dc,color)!=CLR_INVALID &&
               TextOutW(dc,x,y,(const WCHAR*)(text+r[9]),(int)r[10]);
        if (!selected(SelectObject(dc,old))) ok=0;
        if (!release_owned(font,outstanding)) ok=0;
        return ok;
    }

    int fill=(op==2 || op==4);
    HPEN pen=fill ? (HPEN)GetStockObject(NULL_PEN) : CreatePen(PS_SOLID,(int)r[6],color);
    HBRUSH brush=fill ? CreateSolidBrush(color) : (HBRUSH)GetStockObject(NULL_BRUSH);
    if (!pen || !brush) {
        if (pen && !fill) release_owned(pen,outstanding);
        if (brush && fill) release_owned(brush,outstanding);
        return 0;
    }
    HGDIOBJ old_pen=SelectObject(dc,pen);
    if (!selected(old_pen)) {
        release_owned(fill ? (HGDIOBJ)brush : (HGDIOBJ)pen,outstanding);
        return 0;
    }
    HGDIOBJ old_brush=SelectObject(dc,brush);
    int ok=selected(old_brush);
    if (ok) {
        if (op==1) {
            ok=(x==x2 && y==y2) ? SetPixelV(dc,x,y,color) :
                (MoveToEx(dc,x,y,NULL) && LineTo(dc,x2,y2));
        } else if (op==2 || op==3) ok=Rectangle(dc,x,y,x2,y2);
        else ok=Ellipse(dc,x,y,x2,y2);
        if (!selected(SelectObject(dc,old_brush))) ok=0;
    }
    if (!selected(SelectObject(dc,old_pen))) ok=0;
    if (!release_owned(fill ? (HGDIOBJ)brush : (HGDIOBJ)pen,outstanding)) ok=0;
    return ok;
}

uint32_t blood_gdi_render(uint32_t w,uint32_t h,uint32_t clear,
                         const uint32_t *cmd,uint64_t count,
                         const uint16_t *text,uint64_t ntext,
                         uint8_t *rgba,uint64_t bytes) {
    if (!validate(w,h,clear,cmd,count,text,ntext,rgba,bytes)) return 1;
    HDC dc=CreateCompatibleDC(NULL); /* Compatible memory DC, never screen contents. */
    if (!dc) return 2;
    BITMAPINFO info;
    memset(&info,0,sizeof(info));
    info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
    info.bmiHeader.biWidth=(LONG)w;
    info.bmiHeader.biHeight=-(LONG)h; /* top-down, tightly packed 32 bpp */
    info.bmiHeader.biPlanes=1;
    info.bmiHeader.biBitCount=32;
    info.bmiHeader.biCompression=BI_RGB;
    uint8_t *pixels=NULL;
    HBITMAP bitmap=CreateDIBSection(dc,&info,DIB_RGB_COLORS,(void**)&pixels,NULL,0);
    uint32_t status=2;
    HGDIOBJ outstanding=NULL;
    if (bitmap && pixels) {
        HGDIOBJ old=SelectObject(dc,bitmap);
        if (selected(old)) {
            /* Seed known RGB; alpha from GDI's BI_RGB DIB is undefined and ignored. */
            for (uint64_t i=0; i<bytes; i+=4) {
                pixels[i]=(uint8_t)(clear>>16); pixels[i+1]=(uint8_t)(clear>>8);
                pixels[i+2]=(uint8_t)clear; pixels[i+3]=0;
            }
            status=0;
            for (uint64_t i=0; i<count; i+=RECORD) {
                if (!draw_one(dc,cmd+i,text,&outstanding)) { status=3; break; }
            }
            if (!GdiFlush()) status=3;
            if (!status) {
                for (uint64_t i=0; i<bytes; i+=4) {
                    rgba[i]=pixels[i+2]; rgba[i+1]=pixels[i+1]; rgba[i+2]=pixels[i]; rgba[i+3]=255;
                }
            }
            if (!selected(SelectObject(dc,old))) status=3;
        }
    }
    /* Delete the DC before the bitmap if it could not be deselected; this also
       releases the DC's reference on the DIB on all error paths. */
    if (!DeleteDC(dc)) status=3;
    if (outstanding && !DeleteObject(outstanding)) status=3;
    if (bitmap && !DeleteObject(bitmap)) status=3;
    return status;
}
#else
uint32_t blood_gdi_render(uint32_t w,uint32_t h,uint32_t clear,
                         const uint32_t *cmd,uint64_t count,
                         const uint16_t *text,uint64_t ntext,
                         uint8_t *rgba,uint64_t bytes) {
    (void)w;(void)h;(void)clear;(void)cmd;(void)count;(void)text;(void)ntext;(void)rgba;(void)bytes;
    return 4;
}
#endif
