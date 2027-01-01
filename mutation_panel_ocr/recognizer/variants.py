# -*- coding: utf-8 -*-
"""Image-variant recognizer: preprocessing + pluggable OCR engines."""
from core import engines, io_utils, preprocess

from .base import Recognition, Recognizer


class VariantRecognizer(Recognizer):
    name = "image_variants"

    def __init__(self, box=None, psms=(6, 4), backend="tesseract",
                 whitelist=False, workers=1):
        self.box = box
        self.psms = psms
        self.backend = backend
        self.whitelist = whitelist
        self.workers = workers

    def recognize(self, image, key="image", **kwargs):
        variants = dict(preprocess.make_variants(image, box=self.box))
        texts = {}
        for psm in self.psms:
            names = list(variants)
            outs = engines.run(self.backend, [variants[n] for n in names],
                               psm=psm, workers=self.workers,
                               whitelist=self.whitelist)
            for n, t in zip(names, outs):
                texts[f"{n}_psm{psm}"] = t
        seg_fn = kwargs.get("segment_fn")
        declared = None
        if seg_fn is not None:
            for t in texts.values():
                d, _ = seg_fn(t)
                if d is not None:
                    declared = d
                    break
        return Recognition(key=key, texts=texts, declared=declared,
                           variant_count=len(texts))
