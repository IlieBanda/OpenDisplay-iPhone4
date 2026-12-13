"""Exercise the production name setter and hello on the host without networking."""
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[1]
source = (root / 'receiver/ODReceiver.m').read_text()
def method(signature):
    start = source.index(signature)
    end = source.find('\n- (', start + len(signature))
    return source[start:end]
harness = r'''
#import <Foundation/Foundation.h>
#include <assert.h>
@interface TestDefaults : NSObject
+ (id)standardUserDefaults;
- (void)setObject:(id)value forKey:(NSString *)key;
@end
@implementation TestDefaults
+ (id)standardUserDefaults { static id d; if (!d) d = [self new]; return d; }
- (void)setObject:(id)value forKey:(NSString *)key {}
@end
#define NSUserDefaults TestDefaults
@interface MockService : NSObject
- (void)stop;
@end
@implementation MockService
- (void)stop {}
@end
@interface ODReceiver : NSObject {
@public
    NSString *_serviceName, *_identity;
    BOOL _portrait;
    NSUInteger _generation, announcements, sends;
    MockService *_service;
    NSDictionary *sent;
}
@property(nonatomic,copy) NSString *serviceName;
- (void)advertise:(NSUInteger)generation;
- (void)sendControl:(NSDictionary *)message;
- (NSDictionary *)hello;
@end
@implementation ODReceiver
- (void)advertise:(NSUInteger)generation { assert(generation == _generation); ++announcements; _service = [MockService new]; }
- (void)sendControl:(NSDictionary *)message { sent = message; ++sends; }
'''
for signature in ('- (NSString *)serviceName', '- (void)setServiceName:', '- (NSDictionary *)hello'):
    harness += method(signature) + '\n'
harness += r'''
@end
int main(void) { @autoreleasepool {
    ODReceiver *r = [ODReceiver new]; r->_identity = @"stable-id"; r->_serviceName = @"iPhone 4";
    r->_service = [MockService new];
    r.serviceName = @"  Desk phone \n";
    assert([r.serviceName isEqual:@"Desk phone"] && r->announcements == 1 && r->sends == 1);
    assert([r->sent[@"device"] isEqual:@"Desk phone"] && [r->sent[@"id"] isEqual:@"stable-id"]);
    r.serviceName = @"Desk phone"; assert(r->announcements == 1 && r->sends == 1);
    r.serviceName = @" \n"; assert([r.serviceName isEqual:@"iPhone 4"]);
    r.serviceName = [@"é" stringByPaddingToLength:100 withString:@"é" startingAtIndex:0];
    assert([r.serviceName lengthOfBytesUsingEncoding:NSUTF8StringEncoding] == 62);
    r.serviceName = [@"📱" stringByPaddingToLength:100 withString:@"📱" startingAtIndex:0];
    assert([r.serviceName lengthOfBytesUsingEncoding:NSUTF8StringEncoding] == 60);
    NSDictionary *landscape = [r hello]; r->_portrait = YES; NSDictionary *portrait = [r hello];
    assert([landscape[@"pixelsWide"] intValue] == 960 && [portrait[@"pixelsWide"] intValue] == 640);
    assert([portrait[@"id"] isEqual:@"stable-id"] && [portrait[@"pv"] intValue] == 3);
    assert([portrait[@"videoCaps"][0][@"maxFrameRate"] intValue] == 60);
    puts("PASS: device-name trimming, UTF-8 bounds, unchanged-name no-op and stable hello identity/capabilities");
} }
'''
build = root / 'build'
build.mkdir(exist_ok=True)
path = build / 'settings_test.m'
path.write_text(harness)
subprocess.run(['xcrun','clang','-fobjc-arc','-Wall','-Wextra','-Werror','-Wno-unused-parameter',
                '-fsanitize=address,undefined','-framework','Foundation',str(path),'-o',str(build/'settings_test')],check=True)
subprocess.run([str(build/'settings_test')],check=True)
