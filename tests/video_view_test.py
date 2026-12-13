"""Run the production mailbox/display-tick methods with host-side UIKit/CV stubs."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
source = (root / 'receiver/ODVideoView.m').read_text()

def method(signature):
    start = source.index(signature)
    end = source.find('\n- (', start + len(signature))
    return source[start:end if end >= 0 else source.index('\n@end', start)]

harness = r'''
#import <Foundation/Foundation.h>
#import <CoreGraphics/CoreGraphics.h>
#include <assert.h>
#include <math.h>
#include <stdint.h>
typedef struct { int refs, identifier; } Pixel;
typedef Pixel *CVPixelBufferRef;
static void CVPixelBufferRetain(Pixel *p) { assert(p->refs > 0); ++p->refs; }
static void CVPixelBufferRelease(Pixel *p) { assert(p->refs > 0); --p->refs; }
@interface UIImage : NSObject
+ (id)imageWithData:(NSData *)data;
@end
@implementation UIImage
+ (id)imageWithData:(NSData *)data { return [self new]; }
@end
@interface UIImageView : NSObject
@property(nonatomic, strong) UIImage *image;
@property(nonatomic) CGRect frame;
@property(nonatomic) BOOL hidden;
@end
@implementation UIImageView
@end
typedef NSObject CADisplayLink;
static NSData *cursorPNG(id value) { return [value isKindOfClass:[NSString class]] ? [NSData data] : nil; }
static double number(id value, double fallback) {
    if (![value isKindOfClass:[NSNumber class]]) return fallback;
    double n = [value doubleValue]; return isfinite(n) ? n : fallback;
}
@interface ODVideoView : NSObject {
@public
    Pixel *_pendingImage;
    BOOL _cursorResetPending, _cursorVisible, _hasImage, _redraw;
    NSDictionary *_cursorPosition, *_cursorSprite;
    UIImageView *_cursorView;
    NSUInteger _cursorSequence;
    double _cursorX, _cursorY, _cursorW, _cursorH, _cursorAX, _cursorAY;
    CGRect _videoRect;
    int displayed;
}
- (void)offerImage:(Pixel *)image;
- (Pixel *)takePendingImage;
- (void)tick:(CADisplayLink *)link;
- (void)offerCursor:(NSDictionary *)message;
@end
@implementation ODVideoView
- (void)display {
    Pixel *p = [self takePendingImage];
    if (p) { displayed = p->identifier; CVPixelBufferRelease(p); }
    _redraw = NO;
}
'''
for signature in ('- (void)offerImage:', '- (CVPixelBufferRef)takePendingImage',
                  '- (void)tick:', '- (void)offerCursor:'):
    harness += method(signature) + '\n'
harness += r'''
@end
int main(void) { @autoreleasepool {
    ODVideoView *v = [ODVideoView new]; v->_cursorView = [UIImageView new];
    Pixel first = {1, 1}, second = {1, 2}, third = {1, 3};
    [v offerImage:&first]; [v tick:nil];
    assert(v->displayed == 1 && first.refs == 1 && !v->_pendingImage);
    [v offerImage:&first]; [v offerImage:&second]; [v offerImage:&third];
    assert(first.refs == 1 && second.refs == 1 && third.refs == 2);
    [v tick:nil];
    assert(v->displayed == 3 && third.refs == 1 && ![v takePendingImage]);
    [v offerCursor:@{@"type":@"cursor",@"s":@1000,@"v":@1}]; [v tick:nil];
    assert(v->_cursorSequence == 1000);
    [v offerCursor:@{@"type":@"cursorImg",@"png":@"old"}];
    [v offerCursor:@{@"type":@"cursorReset"}];
    [v offerCursor:@{@"type":@"cursor",@"s":@1,@"v":@1,@"x":@0.5}];
    [v tick:nil];
    assert(v->_cursorSequence == 1 && v->_cursorVisible && v->_cursorX == 0.5);
    assert(!v->_cursorView.image && !v->_cursorSprite);
    [v offerCursor:@{@"type":@"cursorReset"}];
    [v offerCursor:@{@"type":@"cursorImg",@"png":@"new"}];
    [v offerCursor:@{@"type":@"cursor",@"s":@2,@"v":@1}]; [v tick:nil];
    assert(v->_cursorSequence == 2 && v->_cursorView.image);
    [v offerCursor:@{@"type":@"cursor",@"s":@1,@"x":@0.9}]; [v tick:nil];
    assert(v->_cursorSequence == 2 && v->_cursorX == 0);
    [v offerCursor:@{@"type":@"cursorReset"}]; [v tick:nil];
    assert(!v->_cursorVisible && !v->_cursorSequence && !v->_cursorView.image);
    puts("PASS: first frame, newest frame, buffer ownership, cursor reset ordering and stale sequences");
} }
'''
build = root / 'build'
build.mkdir(exist_ok=True)
path = build / 'video_view_test.m'
path.write_text(harness)
subprocess.run(['xcrun', 'clang', '-fobjc-arc', '-Wall', '-Wextra', '-Werror',
                '-Wno-unused-parameter', '-fsanitize=address,undefined',
                '-framework', 'Foundation', '-framework', 'CoreGraphics',
                str(path), '-o', str(build / 'video_view_test')], check=True)
subprocess.run([str(build / 'video_view_test')], check=True)
