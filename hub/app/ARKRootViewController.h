#import <UIKit/UIKit.h>

@interface ARKRootViewController : UITableViewController <UIAlertViewDelegate, UITextFieldDelegate> {
    NSMutableDictionary *_status;     /* parsed `ark status` */
    NSString *_output;                /* last command output, shown in the console row */
    BOOL _busy;
}
@end
