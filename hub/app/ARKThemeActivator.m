#import "ARKThemeActivator.h"

#define PREFS @"/var/mobile/Library/Preferences"

static BOOL exists(NSString *p) { return [[NSFileManager defaultManager] fileExistsAtPath:p]; }

static NSString *jb(NSString *p) {   /* rootless keeps jailbreak files under /var/jb; rootful/roothide paths as-is */
    if (exists([@"/var/jb" stringByAppendingString:p])) return [@"/var/jb" stringByAppendingString:p];
    return p;
}

@implementation ARKThemeActivator

+ (NSArray *)installedEngines {
    /* dpkg's own status database, same package ids the agent reports (WinterBoard: winterboard; Anemone 2/3:
     * com.anemonetheming.anemone / .anemone3, which also Provide winterboard; SnowBoard: com.spark.snowboard) */
    NSString *status = [NSString stringWithContentsOfFile:jb(@"/var/lib/dpkg/status") encoding:NSUTF8StringEncoding error:NULL];
    NSMutableArray *e = [NSMutableArray array];
    BOOL wb = NO, anem = NO, snow = NO;
    for (NSString *stanza in [status componentsSeparatedByString:@"\n\n"]) {
        if ([stanza rangeOfString:@"Status: install ok installed"].location == NSNotFound) continue;
        if ([stanza hasPrefix:@"Package: winterboard\n"]) wb = YES;
        if ([stanza hasPrefix:@"Package: com.anemonetheming.anemone\n"] ||
            [stanza hasPrefix:@"Package: com.anemonetheming.anemone3\n"]) anem = YES;
        if ([stanza hasPrefix:@"Package: com.spark.snowboard\n"]) snow = YES;
    }
    if (wb) [e addObject:@"WinterBoard"];
    if (anem) [e addObject:@"Anemone"];
    if (snow) [e addObject:@"SnowBoard"];
    return e;
}

+ (BOOL)winterboard:(NSString *)name {
    NSString *path = [PREFS stringByAppendingPathComponent:@"com.saurik.WinterBoard.plist"];
    NSMutableDictionary *s = [NSMutableDictionary dictionaryWithContentsOfFile:path];
    if (!s) s = [NSMutableDictionary dictionary];
    NSMutableArray *themes = [NSMutableArray array];
    BOOL found = NO;
    for (NSDictionary *t in [s objectForKey:@"Themes"]) {
        if ([[t objectForKey:@"Name"] isEqualToString:name]) {
            NSMutableDictionary *m = [[t mutableCopy] autorelease];
            [m setObject:[NSNumber numberWithBool:YES] forKey:@"Active"];
            [themes insertObject:m atIndex:0];          /* first = highest priority */
            found = YES;
        } else {
            [themes addObject:t];
        }
    }
    if (!found)
        [themes insertObject:[NSDictionary dictionaryWithObjectsAndKeys:name, @"Name",
                              [NSNumber numberWithBool:YES], @"Active", nil] atIndex:0];
    [s setObject:themes forKey:@"Themes"];
    return [s writeToFile:path atomically:YES];
}

+ (BOOL)anemone:(NSString *)name {
    NSString *path = [PREFS stringByAppendingPathComponent:@"com.anemoneteam.anemone.plist"];
    NSMutableDictionary *s = [NSMutableDictionary dictionaryWithContentsOfFile:path];
    if (!s) s = [NSMutableDictionary dictionary];
    NSMutableDictionary *entry = [[[s objectForKey:name] mutableCopy] autorelease];
    if (!entry) entry = [NSMutableDictionary dictionary];
    [entry setObject:[NSNumber numberWithBool:YES] forKey:@"Enabled"];
    [s setObject:entry forKey:name];
    BOOL ok = [s writeToFile:path atomically:YES];
    NSString *opath = [PREFS stringByAppendingPathComponent:@"com.anemoneteam.anemoneordering.plist"];
    NSMutableArray *order = [NSMutableArray arrayWithContentsOfFile:opath];
    if (order) {
        NSString *entryName = [name stringByAppendingString:@".theme"];
        [order removeObject:entryName];
        [order insertObject:entryName atIndex:0];
        ok = [order writeToFile:opath atomically:YES] && ok;
    }
    return ok;
}

+ (NSString *)activate:(NSString *)themeName {
    NSArray *engines = [self installedEngines];
    if ([engines count] == 0)
        return @"No theme engine installed. Install WinterBoard, Anemone or SnowBoard from your package manager.";
    NSMutableArray *done = [NSMutableArray array];
    if ([engines containsObject:@"WinterBoard"])
        [done addObject:[self winterboard:themeName] ? @"WinterBoard: on" : @"WinterBoard: could not write prefs"];
    if ([engines containsObject:@"Anemone"])
        [done addObject:[self anemone:themeName] ? @"Anemone: on" : @"Anemone: could not write prefs"];
    if ([engines containsObject:@"SnowBoard"])
        [done addObject:[NSString stringWithFormat:@"SnowBoard: enable \"%@\" once in Settings > SnowBoard", themeName]];
    [done addObject:@"Respring to see it."];
    return [done componentsJoinedByString:@"\n"];
}

@end
