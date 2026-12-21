#import <Foundation/Foundation.h>

/* Turns a theme on in whichever engines are installed, writing each engine's own preference format exactly as
 * its source reads it:
 *   WinterBoard  /var/mobile/Library/Preferences/com.saurik.WinterBoard.plist  Themes = [{Name, Active}]
 *                (r-plus/WinterBoard Library.mm "Load Settings.plist")
 *   Anemone      /var/mobile/Library/Preferences/com.anemoneteam.anemone.plist  {Name: {Enabled: YES}}, and the
 *                ordering list com.anemoneteam.anemoneordering.plist when it exists ("Name.theme" entries),
 *                because Anemone takes its theme list from that file when present
 *                (AnemoneTeam/Anemone-OSS core/ANEMSettingsManager.mm -themeSettings)
 *   SnowBoard    closed source; its preference format is not documented in any archived source, so it is never
 *                written here: the user enables the theme once in Settings > SnowBoard. */
@interface ARKThemeActivator : NSObject
+ (NSArray *)installedEngines;                    /* @"WinterBoard", @"Anemone", @"SnowBoard" */
+ (NSString *)activate:(NSString *)themeName;     /* returns a human summary of what was done */
@end
