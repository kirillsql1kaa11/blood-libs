#import <AppKit/AppKit.h>
#include <stdint.h>
uint32_t bui_host_appearance(void) {
    @autoreleasepool {
        /* Global preference, not the appearance an individual app window overrides. */
        NSDictionary *global = [[NSUserDefaults standardUserDefaults] persistentDomainForName:NSGlobalDomain];
        uint32_t flags=0;
        if (global) {
            id style=global[@"AppleInterfaceStyle"];
            flags=[style isEqual:@"Dark"] ? 3u : 1u;
        }
        NSWorkspace *workspace=[NSWorkspace sharedWorkspace];
        if ([workspace respondsToSelector:@selector(accessibilityDisplayShouldReduceMotion)])
            flags |= [workspace accessibilityDisplayShouldReduceMotion] ? 12u : 4u;
        return flags;
    }
}
