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
            from collections import Counter
            ds = Counter(d for d, _ in (seg_fn(t) for t in texts.values())
                         if d is not None)
            if ds:
                # Use the majority declared count across OCR variants.
                declared = ds.most_common(1)[0][0]
        return Recognition(key=key, texts=texts, declared=declared,
                           variant_count=len(texts))
