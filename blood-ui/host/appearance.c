/* Bit 0/1: colour known/dark. Bit 2/3: motion known/reduced. Missing
 * settings deliberately stay unknown. Read during app setup/refresh, never per paint. */
#include <stdint.h>
#if defined(_WIN32)
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
uint32_t bui_host_appearance(void) {
    DWORD type=0, light=0, size=sizeof(light); HKEY key=0; uint32_t flags=0; BOOL anim=TRUE;
    if (RegOpenKeyExW(HKEY_CURRENT_USER,L"Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize",0,KEY_QUERY_VALUE,&key)==ERROR_SUCCESS) {
        if (RegQueryValueExW(key,L"AppsUseLightTheme",0,&type,(BYTE*)&light,&size)==ERROR_SUCCESS &&
            type==REG_DWORD && size==sizeof(light) && light<=1) flags=light ? 1u : 3u;
        RegCloseKey(key);
    }
    if (SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION,0,&anim,0)) flags |= anim ? 4u : 12u;
    return flags;
}
#elif defined(__linux__)
#include <dlfcn.h>
#include <stdlib.h>
#include <pthread.h>
#include <string.h>
/* Runtime-optional GIO: headless and non-GNOME hosts need no headers or linker dependency. */
typedef struct {
    void *(*bus_get)(int,void*,void**);
    void *(*call)(void*,const char*,const char*,const char*,const char*,void*,const void*,int,int,void*,void**);
    void *(*make)(const char*,...);
    void *(*child)(void*,size_t);
    void *(*unbox)(void*);
    const char *(*type)(void*);
    unsigned (*uint_value)(void*);
    void (*dropv)(void*);
    void (*unref)(void*);
    void *(*source)(void);
    void *(*lookup)(void*,const char*,int);
    int (*has)(void*,const char*);
    void *(*settings)(void*,void*,const char*);
    char *(*string)(void*,const char*);
    int (*boolean)(void*,const char*);
    void (*drops)(void*);
    void (*freep)(void*);
} BuiGio;

static unsigned read_portal(BuiGio *g) {
    if (!getenv("DBUS_SESSION_BUS_ADDRESS") || !g->bus_get || !g->call || !g->make || !g->child ||
        !g->unbox || !g->type || !g->uint_value || !g->dropv || !g->unref) return 0;
    void *bus=g->bus_get(2 /* G_BUS_TYPE_SESSION */,0,0);
    if (!bus) return 0;
    unsigned flags=0;
    /* Do not autostart a service or wait indefinitely when a portal isn't present. */
    void *reply=g->call(bus,"org.freedesktop.portal.Desktop","/org/freedesktop/portal/desktop",
        "org.freedesktop.portal.Settings","Read",g->make("(ss)","org.freedesktop.appearance","color-scheme"),
        0,1 /* G_DBUS_CALL_FLAGS_NO_AUTO_START */,250,0,0);
    if (reply) {
        if (!strcmp(g->type(reply),"(v)")) {
            void *item=g->child(reply,0);
            for (int i=0;i<3 && !strcmp(g->type(item),"v");i++) {
                void *inner=g->unbox(item); g->dropv(item); item=inner;
            }
            if (!strcmp(g->type(item),"u")) {
                unsigned v=g->uint_value(item); flags=v==1 ? 3u : v==2 ? 1u : 0u;
            }
            g->dropv(item);
        }
        g->dropv(reply);
    }
    g->unref(bus); return flags;
}
/* GIO can own background threads. Keep one process-lifetime handle rather than
 * unloading its code while a GLib worker is finishing. */
static pthread_once_t gio_once=PTHREAD_ONCE_INIT;
static void *gio_lib;
static void open_gio(void) { gio_lib=dlopen("libgio-2.0.so.0",RTLD_LAZY|RTLD_LOCAL); }
uint32_t bui_host_appearance(void) {
    if (!getenv("DBUS_SESSION_BUS_ADDRESS") && !getenv("DISPLAY") &&
        !getenv("WAYLAND_DISPLAY") && !getenv("GSETTINGS_BACKEND")) return 0;
    pthread_once(&gio_once,open_gio);
    void *lib=gio_lib;
    if (!lib) return 0;
    BuiGio g={0};
#define GET(field,symbol) do { void *p=dlsym(lib,symbol); _Static_assert(sizeof(g.field)==sizeof(p),"POSIX dlsym pointer size"); memcpy(&g.field,&p,sizeof(p)); } while(0)
    GET(bus_get,"g_bus_get_sync"); GET(call,"g_dbus_connection_call_sync"); GET(make,"g_variant_new");
    GET(child,"g_variant_get_child_value"); GET(unbox,"g_variant_get_variant"); GET(type,"g_variant_get_type_string");
    GET(uint_value,"g_variant_get_uint32"); GET(dropv,"g_variant_unref"); GET(unref,"g_object_unref");
    GET(source,"g_settings_schema_source_get_default"); GET(lookup,"g_settings_schema_source_lookup");
    GET(has,"g_settings_schema_has_key"); GET(settings,"g_settings_new_full"); GET(string,"g_settings_get_string");
    GET(boolean,"g_settings_get_boolean"); GET(drops,"g_settings_schema_unref"); GET(freep,"g_free");
#undef GET
    unsigned flags=read_portal(&g);
    if (g.source && g.lookup && g.has && g.settings && g.string && g.boolean && g.unref && g.drops && g.freep) {
        void *src=g.source(); void *schema=src ? g.lookup(src,"org.gnome.desktop.interface",1) : 0;
        if (schema) {
            void *set=g.settings(schema,0,0);
            if (set) {
                if (!(flags&1u) && g.has(schema,"color-scheme")) {
                    char *value=g.string(set,"color-scheme");
                    if (value) {
                        if (!strcmp(value,"prefer-dark")) flags|=3u;
                        if (!strcmp(value,"prefer-light")) flags|=1u;
                        g.freep(value);
                    }
                }
                if (g.has(schema,"enable-animations")) flags|=g.boolean(set,"enable-animations") ? 4u : 12u;
                g.unref(set);
            }
            g.drops(schema);
        }
    }
    return flags;
}
#else
uint32_t bui_host_appearance(void) { return 0; }
#endif
