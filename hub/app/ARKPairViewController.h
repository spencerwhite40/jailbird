#import <UIKit/UIKit.h>

/* Server + pairing code entry (plain text fields: works on every iOS, unlike alert text inputs, which need iOS 5). */
@interface ARKPairViewController : UIViewController <UITextFieldDelegate> {
    id _target;
    SEL _action;
    UITextField *_server, *_code, *_name;
}
- (id)initWithTarget:(id)target action:(SEL)action;
@end
