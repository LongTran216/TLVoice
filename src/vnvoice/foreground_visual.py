"""RC155 opt-in foreground event grouping for white/outlined hard subtitles.

Keep the original images for OCR. Reuse only interiors of short consecutive
runs with the same two threshold masks AND agreement of independently read
endpoints. This is a heuristic, not pixel identity or proof of unchanged text.
"""
import math


def foreground_key(image):
    import numpy as np
    if image.ndim != 2 or image.dtype != np.uint8 or min(image.shape) < 12:
        return None
    bright = image >= 210
    count = int(np.count_nonzero(bright))
    if not max(32, image.size * .001) <= count <= image.size * .16:
        return None
    ys, xs = np.nonzero(bright)
    if xs.max()-xs.min() < 12 or ys.max()-ys.min() < 4:
        return None
    # A white glyph with a dark border must have substantial dark support.
    # Compare only foreground candidates; bright moving scenery invalidates the key.
    radius = 4 if image.shape[1] >= 800 else 2
    near = np.zeros(count, dtype=bool)
    h,w=image.shape
    for dy,dx in ((0,-radius),(0,radius),(-radius,0),(radius,0),
                  (-radius,-radius),(-radius,radius),(radius,-radius),(radius,radius)):
        yy,xx=ys+dy,xs+dx
        valid=(yy>=0)&(yy<h)&(xx>=0)&(xx<w)
        near[valid] |= image[yy[valid],xx[valid]] <= 70
        # Support can only increase: stop when the original threshold is met.
        if np.count_nonzero(near) / count >= .80:
            break
    if near.mean() < .80:
        return None
    # Exact silhouette at two thresholds, including all other bright pixels.
    return image.shape, np.packbits(bright).tobytes(), np.packbits(image >= 160).tobytes()


def read_foreground_group(group, reader, cache, cancel=None):
    from .video_ocr import check_cancel
    # Fewer than three samples cannot yield a reusable interior.
    if len(group) <= 2:
        check_cancel(cancel)
        keys=[cache.key(image) for _,image in group]
        if hasattr(reader,'batch'):
            cache.prefetch([image for _,image in group],cancel=cancel,keys=keys)
        results=[]
        for (index,image),key in zip(group,keys):
            check_cancel(cancel)
            results.append((index,*cache.read_key(image,key),False))
        return results
    runs=[]
    last_key=None
    exact_keys={}
    mask_cache={}
    for index, image in group:
        check_cancel(cancel)
        exact=cache.key(image)
        exact_keys[index]=exact
        if exact not in mask_cache:
            mask_cache[exact]=foreground_key(image)
        key=mask_cache[exact]
        if (key is not None and key == last_key and runs and len(runs[-1]) < 6
                and index == runs[-1][-1][0] + 1):
            runs[-1].append((index,image))
        else:
            runs.append([(index,image)])
        last_key=key
    anchors=[p for run in runs for p in (run if len(run)<=2 else (run[0],run[-1]))]
    if hasattr(reader,'batch'):
        cache.prefetch([im for _,im in anchors],cancel=cancel,keys=[exact_keys[i] for i,_ in anchors])
    observed={}
    for i,im in anchors:
        check_cancel(cancel)
        observed[i]=cache.read_key(im,exact_keys[i])
    results=[];fallback=[]
    for run in runs:
        check_cancel(cancel)
        a,b=observed[run[0][0]],observed[run[-1][0]]
        agreed=(len(run)>2 and str(a[0]).strip() and a[0]==b[0]
                and all(math.isfinite(float(v[1])) and float(v[1])>=.95 for v in (a,b)))
        for i,im in run:
            if i in observed:
                results.append((i,*observed[i],False))
            elif agreed:
                results.append((i,a[0],min(a[1],b[1]),'foreground'))
            else:
                fallback.append((len(results),i,im));results.append(None)
    if fallback and hasattr(reader,'batch'):
        cache.prefetch([im for _,_,im in fallback],cancel=cancel,keys=[exact_keys[i] for _,i,_ in fallback])
    for pos,i,im in fallback:
        check_cancel(cancel)
        results[pos]=(i,*cache.read_key(im,exact_keys[i]),False)
    return results
