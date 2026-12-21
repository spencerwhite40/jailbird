#import "ARKAppDelegate.h"
#import "ARKRootViewController.h"
#import "ARKStyle.h"

@implementation ARKAppDelegate

- (void)applicationDidFinishLaunching:(UIApplication *)application {
    _window = [[UIWindow alloc] initWithFrame:[[UIScreen mainScreen] bounds]];
    ARKRootViewController *root = [[[ARKRootViewController alloc] init] autorelease];
    _nav = [[UINavigationController alloc] initWithRootViewController:root];
    _nav.navigationBar.barStyle = UIBarStyleBlack;
    _nav.navigationBar.tintColor = ARKGreenMid();
    _window.backgroundColor = ARKBlack();
    if ([_window respondsToSelector:@selector(setRootViewController:)])   /* iOS 4+ */
        [_window setRootViewController:_nav];
    else
        [_window addSubview:_nav.view];
    [_window makeKeyAndVisible];
}

- (void)dealloc {
    [_nav release];
    [_window release];
    [super dealloc];
}

@end
