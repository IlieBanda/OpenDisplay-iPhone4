#import <UIKit/UIKit.h>
@class ODReceiver;
@interface ODSettingsController : UITableViewController <UITextFieldDelegate>
@property(nonatomic, copy) void (^onOverlayChanged)(BOOL);
- (id)initWithReceiver:(ODReceiver *)receiver stats:(NSString *)stats;
@end
