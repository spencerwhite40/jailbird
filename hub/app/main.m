#import <UIKit/UIKit.h>
#import "ARKAppDelegate.h"

int main(int argc, char *argv[]) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    int ret = UIApplicationMain(argc, argv, nil, NSStringFromClass([ARKAppDelegate class]));
    [pool release];
    return ret;
}
