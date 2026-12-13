#import "ODSettingsController.h"
#import "ODReceiver.h"
#import "ODLog.h"

@interface ODSettingsController ()
@property(nonatomic,strong) ODReceiver *receiver;
@property(nonatomic,copy) NSString *stats;
@property(nonatomic,strong) UITextField *nameField;
@end

@implementation ODSettingsController
- (id)initWithReceiver:(ODReceiver *)receiver stats:(NSString *)stats {
    if ((self = [super initWithStyle:UITableViewStyleGrouped])) {
        self.receiver = receiver; self.stats = stats;
        self.title = @"Settings & Help";
        self.navigationItem.rightBarButtonItem = [[UIBarButtonItem alloc] initWithBarButtonSystemItem:UIBarButtonSystemItemDone target:self action:@selector(done)];
    }
    return self;
}
- (void)saveName {
    if (!self.nameField) return;
    self.receiver.serviceName = self.nameField.text;
    self.nameField.text = self.receiver.serviceName;
}
- (void)done { [self saveName]; [self dismissViewControllerAnimated:YES completion:nil]; }
- (BOOL)textFieldShouldReturn:(UITextField *)field { [field resignFirstResponder]; return YES; }
- (void)textFieldDidEndEditing:(UITextField *)field { [self saveName]; }
- (void)overlayChanged:(UISwitch *)control {
    [[NSUserDefaults standardUserDefaults] setBool:control.on forKey:@"showAnalytics"];
    if (self.onOverlayChanged) self.onOverlayChanged(control.on);
}
- (NSInteger)numberOfSectionsInTableView:(UITableView *)tableView { return 6; }
- (NSInteger)tableView:(UITableView *)tableView numberOfRowsInSection:(NSInteger)section {
    const NSInteger rows[] = {2,1,1,1,3,3}; return rows[section];
}
- (NSString *)tableView:(UITableView *)tableView titleForHeaderInSection:(NSInteger)section {
    return @[@"Status",@"Name",@"Analytics",@"Diagnostics",@"How to connect",@"About"][section];
}
- (NSString *)tableView:(UITableView *)tableView titleForFooterInSection:(NSInteger)section {
    if (section == 1) return @"Shown in OpenDisplay on your Mac. Changes apply when you finish editing.";
    if (section == 2) return @"Shows presentation FPS, decode FPS and the latest decode time. OpenGL ES 2 is the renderer on iOS 6. End-to-end latency is not measured.";
    if (section == 3) return @"Read, copy or share the connection log when reporting a problem. Nothing is sent automatically.";
    return nil;
}
- (CGFloat)tableView:(UITableView *)tableView heightForRowAtIndexPath:(NSIndexPath *)path {
    return path.section == 0 || path.section == 4 ? 88 : 44;
}
- (UITableViewCell *)tableView:(UITableView *)tableView cellForRowAtIndexPath:(NSIndexPath *)path {
    UITableViewCell *cell = [[UITableViewCell alloc] initWithStyle:UITableViewCellStyleSubtitle reuseIdentifier:nil];
    cell.textLabel.font = [UIFont systemFontOfSize:15];
    cell.textLabel.numberOfLines = 0; cell.detailTextLabel.numberOfLines = 0;
    cell.selectionStyle = UITableViewCellSelectionStyleNone;
    if (path.section == 0) {
        cell.textLabel.text = path.row == 0 ? @"Connection" : @"Performance";
        cell.detailTextLabel.text = path.row == 0 ? self.receiver.connectionStatus : (self.stats ?: @"No performance sample yet");
    } else if (path.section == 1) {
        if (!self.nameField) {
            self.nameField = [[UITextField alloc] initWithFrame:CGRectZero];
            self.nameField.text = self.receiver.serviceName; self.nameField.delegate = self;
            self.nameField.returnKeyType = UIReturnKeyDone;
            self.nameField.autocorrectionType = UITextAutocorrectionTypeNo;
            self.nameField.clearButtonMode = UITextFieldViewModeWhileEditing;
            self.nameField.accessibilityLabel = @"Device name";
        }
        self.nameField.frame = CGRectMake(12,10,tableView.bounds.size.width-44,24);
        self.nameField.autoresizingMask = UIViewAutoresizingFlexibleWidth;
        [cell.contentView addSubview:self.nameField];
    } else if (path.section == 2) {
        cell.textLabel.text = @"Performance overlay";
        UISwitch *control = [UISwitch new];
        control.on = [[NSUserDefaults standardUserDefaults] boolForKey:@"showAnalytics"];
        [control addTarget:self action:@selector(overlayChanged:) forControlEvents:UIControlEventValueChanged];
        cell.accessoryView = control;
    } else if (path.section == 3) {
        cell.textLabel.text = @"Connection log"; cell.accessoryType = UITableViewCellAccessoryDisclosureIndicator;
        cell.selectionStyle = UITableViewCellSelectionStyleBlue;
    } else if (path.section == 4) {
        cell.textLabel.text = @[@"USB: connect a data cable and open OpenDisplay on your Mac.",
                               @"Wi-Fi: use the same network and select this device on your Mac.",
                               @"Rotate for portrait or landscape. Tap to click, drag to move, use two fingers to scroll."][path.row];
    } else {
        NSString *version = [[NSBundle mainBundle] objectForInfoDictionaryKey:@"CFBundleShortVersionString"] ?: @"dev";
        cell.textLabel.text = @[[NSString stringWithFormat:@"OpenDisplay 4 · %@",version],@"OpenDisplay website",@"OpenDisplay 4 on GitHub"][path.row];
        if (path.row) { cell.accessoryType = UITableViewCellAccessoryDisclosureIndicator; cell.selectionStyle = UITableViewCellSelectionStyleBlue; }
    }
    return cell;
}
- (void)tableView:(UITableView *)tableView didSelectRowAtIndexPath:(NSIndexPath *)path {
    [self.view endEditing:YES];
    if (path.section == 3) {
        UIViewController *log = [UIViewController new]; log.title = @"Connection log";
        UITextView *text = [[UITextView alloc] initWithFrame:self.view.bounds];
        text.editable = NO; text.font = [UIFont fontWithName:@"Courier" size:12];
        text.text = [NSString stringWithContentsOfFile:ODLogPath() encoding:NSUTF8StringEncoding error:NULL] ?: @"No log yet.";
        log.view = text;
        log.navigationItem.rightBarButtonItem = [[UIBarButtonItem alloc] initWithBarButtonSystemItem:UIBarButtonSystemItemAction target:self action:@selector(shareLog)];
        [self.navigationController pushViewController:log animated:YES];
    } else if (path.section == 5 && path.row) {
        NSString *url = path.row == 1 ? @"https://opendisplay.app" : @"https://github.com/IlieBanda/OpenDisplay-iPhone4";
        [[UIApplication sharedApplication] openURL:[NSURL URLWithString:url]];
    }
    [tableView deselectRowAtIndexPath:path animated:YES];
}
- (void)shareLog {
    NSString *text = [NSString stringWithContentsOfFile:ODLogPath() encoding:NSUTF8StringEncoding error:NULL] ?: @"No log yet.";
    UIActivityViewController *share = [[UIActivityViewController alloc] initWithActivityItems:@[text] applicationActivities:nil];
    [self.navigationController presentViewController:share animated:YES completion:nil];
}
@end
