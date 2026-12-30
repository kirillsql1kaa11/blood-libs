#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    uint64_t size;
    unsigned locks;
    uint8_t bytes[];
} Block;
static Block *system_block;
static uint32_t current_format;
static unsigned opened, busy, reject_set, allocated, close_count, open_count, invalid;

int32_t OpenClipboard(uint64_t hwnd) {
    (void)hwnd;
    ++open_count;
    if (busy || opened) return 0;
    opened = 1;
    return 1;
}
int32_t CloseClipboard(void) {
    if (!opened) { ++invalid; return 0; }
    ++close_count;
    opened = 0;
    return 1;
}
int32_t EmptyClipboard(void) {
    if (!opened) return 0;
    if (system_block) {
        if (system_block->locks) ++invalid;
        free(system_block);
        --allocated;
    }
    system_block = NULL;
    current_format = 0;
    return 1;
}
void *GetClipboardData(uint32_t f) {
    return opened && f == current_format ? system_block : NULL;
}
void *SetClipboardData(uint32_t f, Block *b) {
    if (!opened || !b || b->locks || system_block || reject_set) return NULL;
    system_block = b;
    current_format = f;
    return b;
}
int32_t IsClipboardFormatAvailable(uint32_t f) { return current_format == f; }
void *GlobalAlloc(uint32_t flags, uint64_t n) {
    if (!(flags & 2) || n > 67108864) return NULL;
    Block *b = calloc(1, sizeof(*b) + n);
    if (!b) return NULL;
    ++allocated; b->size = n; return b;
}
void *GlobalFree(Block *b) {
    if (!b || b == system_block || b->locks) { ++invalid; return b; }
    --allocated; free(b); return NULL;
}
void *GlobalLock(Block *b) {
    if (!b) return NULL;
    ++b->locks; return b->bytes;
}
int32_t GlobalUnlock(Block *b) {
    if (!b->locks) { ++invalid; return 0; }
    return --b->locks != 0;
}
uint64_t GlobalSize(Block *b) { return b ? b->size : 0; }
void clip_fixture_mode(uint32_t mode) { busy = mode == 1; reject_set = mode == 2; }
uint32_t clip_fixture_state(uint32_t key) {
    return key == 0 ? allocated : key == 1 ? opened : key == 2 ? invalid :
           key == 3 ? (system_block ? system_block->locks : 0) :
           key == 4 ? open_count : close_count;
}
