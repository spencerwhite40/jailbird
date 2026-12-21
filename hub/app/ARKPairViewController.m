#import "ARKPairViewController.h"
#import "ARKStyle.h"

@implementation ARKPairViewController

- (id)initWithTarget:(id)target action:(SEL)action {
    if ((self = [super init])) {
        _target = target;   /* not retained: the root controller outlives this screen */
        _action = action;
        self.title = @"pair";
    }
    return self;
}

- (UITextField *)field:(NSString *)placeholder y:(CGFloat)y {
    UITextField *f = [[[UITextField alloc] initWithFrame:CGRectMake(20, y, self.view.bounds.size.width - 40, 34)] autorelease];
    f.autoresizingMask = UIViewAutoresizingFlexibleWidth;
    f.borderStyle = UITextBorderStyleLine;
    f.backgroundColor = ARKBlack();
    f.textColor = ARKGreen();
    f.font = ARKMono(15);
    f.placeholder = placeholder;
    f.autocorrectionType = UITextAutocorrectionTypeNo;
    f.autocapitalizationType = UITextAutocapitalizationTypeNone;
    f.delegate = self;
    [self.view addSubview:f];
    return f;
}

- (void)loadView {
    self.view = [[[UIView alloc] initWithFrame:[[UIScreen mainScreen] applicationFrame]] autorelease];
    self.view.backgroundColor = ARKBlack();
    UILabel *l = [[[UILabel alloc] initWithFrame:CGRectMake(20, 12, self.view.bounds.size.width - 40, 60)] autorelease];
    l.autoresizingMask = UIViewAutoresizingFlexibleWidth;
    l.numberOfLines = 3;
    l.backgroundColor = [UIColor clearColor];
    l.textColor = ARKGreenMid();
    l.font = ARKMono(12);
    l.text = @"> server address and the one-time code from `jailbird device pair` (or the desktop app)";
    [self.view addSubview:l];
    _server = [self field:@"server (e.g. 192.168.1.20)" y:80];
    _code = [self field:@"PAIRING-CODE" y:124];
    _code.autocapitalizationType = UITextAutocapitalizationTypeAllCharacters;
    _name = [self field:@"device name (optional)" y:168];
    _name.autocapitalizationType = UITextAutocapitalizationTypeWords;
    UIButton *b = [UIButton buttonWithType:UIButtonTypeCustom];
    b.frame = CGRectMake(20, 220, self.view.bounds.size.width - 40, 44);
    b.autoresizingMask = UIViewAutoresizingFlexibleWidth;
    b.backgroundColor = ARKGreenDim();
    [b setTitle:@"$ pair" forState:UIControlStateNormal];
    [b setTitleColor:ARKGreen() forState:UIControlStateNormal];
    b.titleLabel.font = ARKMono(17);
    [b addTarget:self action:@selector(pair) forControlEvents:UIControlEventTouchUpInside];
    [self.view addSubview:b];
}

- (BOOL)textFieldShouldReturn:(UITextField *)f {
    if (f == _server) [_code becomeFirstResponder];
    else if (f == _code) [_name becomeFirstResponder];
    else [self pair];
    return YES;
}

- (void)pair {
    NSString *server = [_server.text stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]];
    NSString *code = [_code.text stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]];
    NSString *name = [_name.text stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]];
    if (![server length] || [code length] < 12) return;
    NSMutableArray *a = [NSMutableArray arrayWithObjects:server, code, nil];
    if ([name length]) [a addObject:name];
    [_target performSelector:_action withObject:a];
}

@end
