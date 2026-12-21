#import "ARKRootViewController.h"
#import "ARKPairViewController.h"
#import "ARKStyle.h"
#import "ARKThemeActivator.h"
#include <stdio.h>

enum { SecDevice, SecActions, SecConsole, SecCount };
enum { ActCheckin, ActSync, ActActivate, ActRespring, ActSafemode, ActPair, ActCount };

static NSString *helperPath(void) {
    NSString *rootless = @"/var/jb/usr/libexec/arkhelper";
    return [[NSFileManager defaultManager] fileExistsAtPath:rootless] ? rootless : @"/usr/libexec/arkhelper";
}

@implementation ARKRootViewController

- (id)init {
    if ((self = [super initWithStyle:UITableViewStylePlain])) {
        self.title = @"ARK";
        _status = [[NSMutableDictionary alloc] init];
        _output = [@"> ready" copy];
    }
    return self;
}

- (void)dealloc {
    [_status release];
    [_output release];
    [super dealloc];
}

- (void)viewDidLoad {
    [super viewDidLoad];
    self.tableView.backgroundColor = ARKBlack();
    self.tableView.separatorColor = ARKGreenDim();
    [self refresh];
}

#pragma mark - running the agent (through the setuid helper)

/* Runs `arkhelper <args>` and returns stdout+stderr. Arguments are passed through the helper's own allow-list;
 * each one is single-quoted here so nothing reaches a shell unquoted. */
- (NSString *)run:(NSArray *)args {
    NSMutableString *cmd = [NSMutableString stringWithString:helperPath()];
    for (NSString *a in args)
        [cmd appendFormat:@" '%@'", [a stringByReplacingOccurrencesOfString:@"'" withString:@""]];
    [cmd appendString:@" 2>&1"];
    FILE *p = popen([cmd UTF8String], "r");
    if (!p) return @"could not start arkhelper";
    NSMutableData *d = [NSMutableData data];
    char buf[1024];
    size_t n;
    while ((n = fread(buf, 1, sizeof buf, p)) > 0) [d appendBytes:buf length:n];
    int rc = pclose(p);
    NSString *s = [[[NSString alloc] initWithData:d encoding:NSUTF8StringEncoding] autorelease];
    if (!s) s = @"";
    return rc == 0 ? s : [NSString stringWithFormat:@"%@\n[exit %d]", s, WEXITSTATUS(rc)];
}

- (void)runInBackground:(NSArray *)args {
    if (_busy) return;
    _busy = YES;
    [self setOutput:[NSString stringWithFormat:@"> ark %@ ...", [args componentsJoinedByString:@" "]]];
    [self performSelectorInBackground:@selector(worker:) withObject:args];
}

- (void)worker:(NSArray *)args {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    NSString *out = [self run:args];
    [self performSelectorOnMainThread:@selector(finished:) withObject:out waitUntilDone:NO];
    [pool release];
}

- (void)finished:(NSString *)out {
    _busy = NO;
    [self setOutput:out];
    [self refresh];
}

- (void)setOutput:(NSString *)s {
    [_output release];
    _output = [[s stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]] copy];
    [self.tableView reloadData];
}

- (void)refresh {
    [_status removeAllObjects];
    for (NSString *line in [[self run:[NSArray arrayWithObject:@"status"]] componentsSeparatedByString:@"\n"]) {
        NSRange r = [line rangeOfString:@":"];
        if (r.location == NSNotFound) continue;
        NSString *k = [[line substringToIndex:r.location] stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]];
        NSString *v = [[line substringFromIndex:r.location + 1] stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]];
        [_status setObject:v forKey:k];
    }
    [self.tableView reloadData];
}

- (BOOL)enrolled { return [_status objectForKey:@"device"] != nil; }

#pragma mark - table

- (NSInteger)numberOfSectionsInTableView:(UITableView *)tv { return SecCount; }

- (NSInteger)tableView:(UITableView *)tv numberOfRowsInSection:(NSInteger)s {
    if (s == SecDevice) return 4;
    if (s == SecActions) return ActCount;
    return 1;
}

- (NSString *)tableView:(UITableView *)tv titleForHeaderInSection:(NSInteger)s {
    return s == SecDevice ? @"> device" : s == SecActions ? @"> actions" : @"> console";
}

- (CGFloat)tableView:(UITableView *)tv heightForRowAtIndexPath:(NSIndexPath *)ip {
    if (ip.section != SecConsole) return 44;
    CGFloat w = tv.bounds.size.width - 20;
    CGSize sz = [_output sizeWithFont:ARKMono(11) constrainedToSize:CGSizeMake(w, 4000) lineBreakMode:UILineBreakModeWordWrap];
    return MAX(44, sz.height + 20);
}

- (UITableViewCell *)tableView:(UITableView *)tv cellForRowAtIndexPath:(NSIndexPath *)ip {
    NSString *rid = ip.section == SecConsole ? @"console" : @"row";
    UITableViewCell *c = [tv dequeueReusableCellWithIdentifier:rid];
    if (!c) {
        c = [[[UITableViewCell alloc] initWithStyle:UITableViewCellStyleValue1 reuseIdentifier:rid] autorelease];
        c.backgroundColor = ARKBlack();
        c.textLabel.font = ARKMono(15);
        c.textLabel.textColor = ARKGreen();
        c.detailTextLabel.font = ARKMono(12);
        c.detailTextLabel.textColor = ARKGreenMid();
        UIView *sel = [[[UIView alloc] init] autorelease];
        sel.backgroundColor = ARKGreenDim();
        c.selectedBackgroundView = sel;
    }
    c.detailTextLabel.text = nil;
    c.accessoryType = UITableViewCellAccessoryNone;
    if (ip.section == SecDevice) {
        NSArray *keys = [NSArray arrayWithObjects:@"device", @"backend", @"last", @"theme", nil];
        NSArray *labels = [NSArray arrayWithObjects:@"name", @"backend", @"check-in", @"theme", nil];
        NSString *v = [_status objectForKey:[keys objectAtIndex:ip.row]];
        c.textLabel.text = [labels objectAtIndex:ip.row];
        c.detailTextLabel.text = v ? v : (ip.row == 0 ? @"not paired" : @"-");
        c.selectionStyle = UITableViewCellSelectionStyleNone;
    } else if (ip.section == SecActions) {
        NSArray *a = [NSArray arrayWithObjects:@"check in now", @"sync theme", @"activate ARK theme", @"respring",
                      @"safe mode", [self enrolled] ? @"re-pair" : @"pair with backend", nil];
        c.textLabel.text = [NSString stringWithFormat:@"$ %@", [a objectAtIndex:ip.row]];
        c.selectionStyle = UITableViewCellSelectionStyleBlue;
        if (ip.row == ActPair) c.accessoryType = UITableViewCellAccessoryDisclosureIndicator;
    } else {
        c.textLabel.text = _output;
        c.textLabel.font = ARKMono(11);
        c.textLabel.numberOfLines = 0;
        c.textLabel.lineBreakMode = UILineBreakModeWordWrap;
        c.selectionStyle = UITableViewCellSelectionStyleNone;
    }
    return c;
}

- (void)tableView:(UITableView *)tv didSelectRowAtIndexPath:(NSIndexPath *)ip {
    [tv deselectRowAtIndexPath:ip animated:YES];
    if (ip.section != SecActions) return;
    switch (ip.row) {
        case ActCheckin: [self runInBackground:[NSArray arrayWithObject:@"checkin"]]; break;
        case ActSync: [self runInBackground:[NSArray arrayWithObjects:@"theme", @"sync", nil]]; break;
        case ActActivate: {
            NSString *name = [_status objectForKey:@"theme"];
            NSRange r = [name rangeOfString:@" ("];
            name = name ? (r.location == NSNotFound ? name : [name substringToIndex:r.location]) : @"ARK";
            [self setOutput:[ARKThemeActivator activate:name]];
            break;
        }
        case ActRespring: {
            UIAlertView *a = [[[UIAlertView alloc] initWithTitle:@"Respring?" message:@"SpringBoard restarts now."
                                                        delegate:self cancelButtonTitle:@"Cancel"
                                               otherButtonTitles:@"Respring", nil] autorelease];
            a.tag = ActRespring;
            [a show];
            break;
        }
        case ActSafemode: {
            UIAlertView *a = [[[UIAlertView alloc] initWithTitle:@"Safe mode?"
                                                         message:@"SpringBoard restarts with tweaks disabled."
                                                        delegate:self cancelButtonTitle:@"Cancel"
                                               otherButtonTitles:@"Safe mode", nil] autorelease];
            a.tag = ActSafemode;
            [a show];
            break;
        }
        case ActPair: {
            ARKPairViewController *p = [[[ARKPairViewController alloc] initWithTarget:self action:@selector(pairWith:)] autorelease];
            [self.navigationController pushViewController:p animated:YES];
            break;
        }
    }
}

- (void)alertView:(UIAlertView *)a clickedButtonAtIndex:(NSInteger)i {
    if (i == a.cancelButtonIndex) return;
    [self runInBackground:[NSArray arrayWithObject:a.tag == ActRespring ? @"respring" : @"safemode"]];
}

- (void)pairWith:(NSArray *)args {   /* server, code[, name] from ARKPairViewController */
    [self.navigationController popToRootViewControllerAnimated:YES];
    NSMutableArray *a = [NSMutableArray arrayWithObject:@"enroll"];
    [a addObjectsFromArray:args];
    [self runInBackground:a];
}

@end
