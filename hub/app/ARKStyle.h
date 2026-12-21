/* ARK Project brand (brand/palette.json): phosphor green on terminal black, monospace. */
#import <UIKit/UIKit.h>

static inline UIColor *ARKBlack(void) { return [UIColor colorWithRed:5/255.0 green:9/255.0 blue:6/255.0 alpha:1]; }
static inline UIColor *ARKGreen(void) { return [UIColor colorWithRed:51/255.0 green:1 blue:102/255.0 alpha:1]; }
static inline UIColor *ARKGreenMid(void) { return [UIColor colorWithRed:31/255.0 green:190/255.0 blue:78/255.0 alpha:1]; }
static inline UIColor *ARKGreenDim(void) { return [UIColor colorWithRed:18/255.0 green:92/255.0 blue:40/255.0 alpha:1]; }

static inline UIFont *ARKMono(CGFloat size) {
    UIFont *f = [UIFont fontWithName:@"Menlo-Bold" size:size];        /* iOS 7+ */
    if (!f) f = [UIFont fontWithName:@"Courier-Bold" size:size];      /* every iOS */
    return f ? f : [UIFont boldSystemFontOfSize:size];
}
