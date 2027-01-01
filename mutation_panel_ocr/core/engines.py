# -*- coding: utf-8 -*-
"""Pluggable OCR backends.  ``tesseract`` is the portable default; any other
backend can be registered with ``register()`` without touching the pipeline.
"""
from concurrent.futures import ThreadPoolExecutor

BACKENDS = {}


def register(name):
    def deco(fn):
        BACKENDS[name] = fn
        return fn
    return deco


@register("tesseract")
def tesseract(images, psm=6, workers=4):
    """OCR a list of PIL images; returns a list of strings."""
    import pytesseract
    cfg = f"--psm {psm} -c tessedit_char_whitelist=ACDEFGHIKLMNPQRSTVWYacdefghiklmnpqrstvwy0123456789:,;.-()[] "
    def one(im):
        try:
            return pytesseract.image_to_string(im, config=cfg) or ""
        except Exception:
            return ""
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(one, images))


def run(backend, images, **kw):
    if backend not in BACKENDS:
        raise ValueError(f"unknown backend {backend!r}; available: {sorted(BACKENDS)}")
    return BACKENDS[backend](images, **kw)


def available():
    return sorted(BACKENDS)
