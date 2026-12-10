"""Offscreen AppKit vector-to-cell-coverage adapter, no document mutation."""
from AppKit import NSBitmapImageRep,NSGraphicsContext,NSColor,NSAffineTransform,NSCalibratedRGBColorSpace


def raster_coverage(path,scale,x0,bottom,width,height,samples=4,antialias=False):
    if samples not in (1,2,4,8,16):raise ValueError('Unsupported coverage sampling factor')
    if width<=0 or height<=0 or width*height>250000:raise ValueError('Invalid raster extent')
    w,h=width*samples,height*samples
    if w*h>16000000:raise ValueError('Supersampled raster exceeds memory limit')
    rep=NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(None,w,h,8,4,True,False,NSCalibratedRGBColorSpace,0,0)
    if rep is None:raise RuntimeError('Cannot allocate vector raster')
    data_plane=rep.bitmapData()
    buffer=data_plane if isinstance(data_plane,memoryview) else data_plane.as_buffer(rep.bytesPerRow()*h)
    buffer[:]=bytes(len(buffer))
    NSGraphicsContext.saveGraphicsState()
    try:
        context=NSGraphicsContext.graphicsContextWithBitmapImageRep_(rep)
        if context is None:raise RuntimeError('Cannot create bitmap context')
        NSGraphicsContext.setCurrentContext_(context);context.setShouldAntialias_(bool(antialias))
        transform=NSAffineTransform.transform()
        transform.setTransformStruct_((scale*samples,0,0,scale*samples,-x0*samples,-bottom*samples))
        p=path.copy();p.transformUsingAffineTransform_(transform)
        NSColor.whiteColor().setFill();p.fill();context.flushGraphics()
    finally:NSGraphicsContext.restoreGraphicsState()
    data=bytes(buffer);stride=rep.bytesPerRow();den=samples*samples*255
    return [[sum(data[(row*samples+dy)*stride+(col*samples+dx)*4+3]
                 for dy in range(samples) for dx in range(samples))/den
             for col in range(width)] for row in range(height)]
