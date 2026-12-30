/* Native Shell serialization. No execution, resolution, prompting or saving
 * to a guessed location. Returns a bounded in-memory native shortcut. */
#include <stdint.h>
#include <stddef.h>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#define COBJMACROS
#include <windows.h>
#include <objbase.h>
#include <shobjidl.h>
#include <string.h>

static int is_local(const WCHAR *v, uint64_t n) {
    if (n<3 || !(((v[0]>=L'A') && (v[0]<=L'Z')) || ((v[0]>=L'a') && (v[0]<=L'z'))) ||
        v[1]!=L':' || v[2]!=L'\\') return 0;
    for (uint64_t i=2;i<n;i++) {
        WCHAR c=v[i];
        if (c<32 || c==127 || c==L':' || c==L'/' || c==L'"' || c==L'<' ||
            c==L'>' || c==L'|' || c==L'*' || c==L'?') return 0;
    }
    WCHAR root[4]={v[0], L':', L'\\', 0};
    UINT type=GetDriveTypeW(root);
    return type==DRIVE_FIXED || type==DRIVE_REMOVABLE || type==DRIVE_CDROM || type==DRIVE_RAMDISK;
}
uint32_t blood_shortcut_materialize(const uint16_t *input,uint64_t count,
                                  int32_t icon_index,uint32_t directory,
                                  uint8_t *out,uint64_t cap,uint64_t *written) {
    if (!written) return 1;
    *written=0;
    if (!out || cap<80 || cap>1048576 || !input || !count || count>163840 || directory>1) return 1;
    const WCHAR *fields[5]={0};
    uint64_t lengths[5]={0};
    uint64_t at=0;
    for (int i=0;i<5;i++) {
        if (at>=count) return 1;
        fields[i]=(const WCHAR*)(input+at);
        uint64_t start=at;
        while (at<count && input[at]) {
            if (input[at]<32 || input[at]==127) return 1;
            at++;
        }
        if (at==count || at-start>32767) return 1;
        lengths[i]=at-start; at++;
    }
    if (at!=count || !is_local(fields[0],lengths[0]) ||
        (lengths[3] && !is_local(fields[3],lengths[3])) ||
        (lengths[4] && !is_local(fields[4],lengths[4])) ||
        (icon_index!=0 && !lengths[4])) return 1;

    DWORD attrs=GetFileAttributesW(fields[0]);
    if (attrs==INVALID_FILE_ATTRIBUTES || (attrs&FILE_ATTRIBUTE_REPARSE_POINT) ||
        ((attrs&FILE_ATTRIBUTE_DIRECTORY)!=0)!=(directory!=0)) return 1;
    HRESULT init=CoInitializeEx(NULL,COINIT_APARTMENTTHREADED);
    if (FAILED(init) && init!=RPC_E_CHANGED_MODE) return 2;
    uint32_t result=2;
    IShellLinkW *link=NULL;
    IPersistStream *persist=NULL;
    IStream *stream=NULL;
    HGLOBAL memory=NULL;
    void *locked=NULL;

    HRESULT hr=CoCreateInstance(&CLSID_ShellLink,NULL,CLSCTX_INPROC_SERVER,
                                &IID_IShellLinkW,(void**)&link);
    if (FAILED(hr) || !link) goto done;
    // The local path is explicitly selected by the caller. The Shell records its
    // real PIDL/metadata instead of requiring us to invent undocumented PIDLs.
    if (FAILED(IShellLinkW_SetPath(link,fields[0]))) goto done;
    if (lengths[1] && FAILED(IShellLinkW_SetArguments(link,fields[1]))) goto done;
    if (lengths[2] && FAILED(IShellLinkW_SetDescription(link,fields[2]))) goto done;
    if (lengths[3] && FAILED(IShellLinkW_SetWorkingDirectory(link,fields[3]))) goto done;
    if (lengths[4] && FAILED(IShellLinkW_SetIconLocation(link,fields[4],icon_index))) goto done;
    if (FAILED(IShellLinkW_SetShowCmd(link,SW_SHOWNORMAL))) goto done;
    if (FAILED(IShellLinkW_QueryInterface(link,&IID_IPersistStream,(void**)&persist)) || !persist) goto done;
    if (FAILED(CreateStreamOnHGlobal(NULL,TRUE,&stream)) || !stream) goto done;
    if (FAILED(IPersistStream_Save(persist,stream,FALSE))) goto done;
    STATSTG stat;
    memset(&stat,0,sizeof(stat));
    if (FAILED(IStream_Stat(stream,&stat,STATFLAG_NONAME))) goto done;
    if (stat.cbSize.QuadPart<80 || stat.cbSize.QuadPart>cap) { result=3; goto done; }
    if (FAILED(GetHGlobalFromStream(stream,&memory)) || !memory) goto done;
    locked=GlobalLock(memory);
    if (!locked || GlobalSize(memory)<stat.cbSize.QuadPart) goto done;
    memcpy(out,locked,(size_t)stat.cbSize.QuadPart);
    *written=(uint64_t)stat.cbSize.QuadPart;
    result=0;
done:
    if (locked) GlobalUnlock(memory);
    if (stream) IStream_Release(stream);
    if (persist) IPersistStream_Release(persist);
    if (link) IShellLinkW_Release(link);
    if (SUCCEEDED(init)) CoUninitialize();
    return result;
}
#else
uint32_t blood_shortcut_materialize(const uint16_t *input,uint64_t count,
                                  int32_t icon_index,uint32_t directory,
                                  uint8_t *out,uint64_t cap,uint64_t *written) {
    (void)input;(void)count;(void)icon_index;(void)directory;(void)out;(void)cap;
    if (written) *written=0;
    return 4;
}
#endif
