# -*- coding: utf-8 -*-
"""Image variant generation for dark-panel / light-text Nextstrain screenshots.

General-purpose OCR assumes dark text on a light background.  The mutation
panels here are the inverse, and the font is small; a single pre-processing
recipe loses a large fraction of tokens.  We generate a small, deterministic
set of variants and let the voter decide.
"""
from PIL import Image, ImageEnhance, ImageOps, ImageFilter

# (name, crop box or None, scale, invert, contrast, sharpen, binarize)
DEFAULT_VARIANTS = (
    ("v1_plain",   None, 2.0, False, 1.20, False, False),
    ("v2_invert",  None, 2.0, True,  1.25, False, False),
    ("v3_inv_big", None, 3.0, True,  1.35, True,  False),
    ("v4_inv_bin", None, 3.0, True,  1.00, False, True),
    ("v5_gray",    None, 2.6, False, 1.60, True,  False),
)


def make_variants(im, box=None, variants=DEFAULT_VARIANTS):
    """Yield (name, PIL.Image) for each configured variant."""
    if im.mode != "RGB":
        im = im.convert("RGB")
    if box is not None:
        im = im.crop(box)
    for name, vbox, scale, inv, contrast, sharpen, binary in variants:
        c = im.crop(vbox) if vbox else im
        if scale != 1.0:
            c = c.resize((max(1, int(c.width * scale)),
                          max(1, int(c.height * scale))), Image.LANCZOS)
        if inv:
            c = ImageOps.invert(c)
        if contrast != 1.0:
            c = ImageEnhance.Contrast(c).enhance(contrast)
        if sharpen:
            c = c.filter(ImageFilter.UnsharpMask(radius=1, percent=140, threshold=3))
        if binary:
            gray = c.convert("L")
            c = gray.point(lambda p: 255 if p > 150 else 0).convert("RGB")
        yield name, c
