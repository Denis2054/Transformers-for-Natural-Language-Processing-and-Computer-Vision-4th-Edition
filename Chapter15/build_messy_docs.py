#!/usr/bin/env python3
"""
build_messy_docs.py  —  one-time authoring script for the messy_docs_v1 corpus.

WHY THIS LIVES OUTSIDE THE HARNESS
----------------------------------
The Chapter 15 harness (docpipe.ipynb) must GRADE a fixed corpus, never
regenerate it. If the generator lived in the notebook, an innocent edit to the
synthesis (a new font, a different degrade radius, an extra RNG draw) would
silently change the pages the harness scores and quietly move every grounded
number in the chapter. So the generator is authored once, here, and commits two
artifacts the notebook loads read-only and checksum-pins:

  * messy_docs_v1.jsonl          the declarative golden set: one record per
                                 segment {id, page_id, cls, bbox, true_value,
                                 query, checker}. The checker is a data field
                                 ("exact"); the scoring logic lives in the
                                 harness, not in this file.
  * messy_docs_v1_pages.npz      the rendered page images, stored as the exact
                                 PNG bytes im.save(...) produced, so a reload
                                 reproduces identical pixels (grounding masks
                                 real pixels) and identical per-page checksums.

The synthesis below is the ORIGINAL notebook cell, moved verbatim (same seed,
same call order), so the committed artifacts are provably identical to what the
inline code produced. See build_messy_docs.py's companion equivalence check.
"""
import os, io, json, hashlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# --- knobs that the synthesis needs (mirrors config.json; kept literal here so
#     the authoring artifact is reproducible without the notebook) --------------
SEED = 11
N_PAGES = 24
SEGMENT_CLASSES = ["print", "table", "figure", "degraded", "handwriting"]

W, H = 850, 1100  # letter-ish page in pixels


def _font(sz):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def _degrade(img):
    # Simulate a bad scan: blur + slight skew + contrast bleed. Enough to sink the text lane.
    img = img.rotate(random.uniform(-3, 3), fillcolor="white", expand=False)
    img = img.filter(ImageFilter.GaussianBlur(radius=2.2))
    arr = np.asarray(img).astype(np.int16)
    arr = np.clip(arr + np.random.randint(-25, 12, arr.shape), 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def synth_page(page_id):
    # Return (PIL image, list[segment]); each segment: dict(cls,bbox,true_value,query)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    segs = []
    y = 40
    # 1) printed header field (print)
    val = f"INV-{1000+page_id}"
    d.text((40, y), f"Invoice No: {val}", fill="black", font=_font(26))
    segs.append(dict(cls="print", bbox=(40, y, 520, y+34), true_value=val, query="invoice number"))
    y += 70
    # 2) a ruled 2-row table (table); field = the total cell value
    total = f"{random.randint(100,9999)}.{random.randint(0,99):02d}"
    d.rectangle((40, y, 520, y+90), outline="black", width=2)
    d.line((40, y+45, 520, y+45), fill="black", width=1)
    d.line((280, y, 280, y+90), fill="black", width=1)
    d.text((50, y+8), "Item", fill="black", font=_font(20)); d.text((290, y+8), "Amount", fill="black", font=_font(20))
    d.text((50, y+52), "Services", fill="black", font=_font(20)); d.text((290, y+52), total, fill="black", font=_font(20))
    segs.append(dict(cls="table", bbox=(280, y+45, 520, y+90), true_value=total, query="table total amount"))
    y += 120
    # 3) a chart region (figure); field = a semantic reading
    d.rectangle((40, y, 300, y+150), outline="black", width=2)
    for i, hgt in enumerate([40, 90, 130, 70]):
        d.rectangle((60+i*55, y+150-hgt, 100+i*55, y+150), fill="gray")
    peak = "Q3"
    segs.append(dict(cls="figure", bbox=(40, y, 300, y+150), true_value=peak, query="which quarter is the peak bar"))
    y += 180
    # 4) a degraded scanned line (degraded); rendered then degraded at composite time
    acct = f"ACCT{random.randint(100000,999999)}"
    d.text((40, y), f"Account: {acct}", fill="black", font=_font(26))
    segs.append(dict(cls="degraded", bbox=(40, y, 520, y+34), true_value=acct, query="account number"))
    y += 70
    # 5) a handwriting-like stamp (handwriting); italic-ish scrawl the text lane cannot read
    appr = "APPROVED"
    d.text((560, 120), appr, fill=(140,20,20), font=_font(30))
    segs.append(dict(cls="handwriting", bbox=(560, 120, 800, 160), true_value=appr, query="approval stamp text"))

    # Degrade only the degraded region's neighborhood by compositing a degraded strip.
    x0,y0,x1,y1 = segs[3]["bbox"]
    strip = img.crop((0, y0-6, W, y1+6))
    img.paste(_degrade(strip), (0, y0-6))
    return img, segs


def build_corpus(n):
    pages = []
    for pid in range(n):
        im, segs = synth_page(pid)
        buf = io.BytesIO(); im.save(buf, format="PNG")
        checksum = hashlib.sha256(buf.getvalue()).hexdigest()[:12]
        pages.append(dict(page_id=pid, image=im, png=buf.getvalue(), segments=segs, checksum=checksum))
    return pages


def main(outdir="."):
    # Seed exactly as the notebook did (cell 3) before ANY synthesis draw.
    random.seed(SEED); np.random.seed(SEED)
    corpus = build_corpus(N_PAGES)

    # (a) declarative golden set -> JSONL (data only; checker is a field, not code)
    jsonl_path = os.path.join(outdir, "messy_docs_v1.jsonl")
    with open(jsonl_path, "w", encoding="utf-8") as fh:
        for p in corpus:
            for si, s in enumerate(p["segments"]):
                rec = {
                    "id": f"p{p['page_id']:02d}_{s['cls']}",
                    "page_id": p["page_id"],
                    "cls": s["cls"],
                    "bbox": list(s["bbox"]),
                    "true_value": s["true_value"],
                    "query": s["query"],
                    "checker": "exact",
                }
                fh.write(json.dumps(rec) + "\n")

    # (b) rendered pages -> npz of exact PNG bytes (byte-identical reload)
    npz_path = os.path.join(outdir, "messy_docs_v1_pages.npz")
    arrays = {f"page_{p['page_id']}": np.frombuffer(p["png"], dtype=np.uint8) for p in corpus}
    np.savez_compressed(npz_path, **arrays)

    # (c) manifest: per-page checksums + a SHA-256 pin over the JSONL
    with open(jsonl_path, "rb") as fh:
        suite_sha = hashlib.sha256(fh.read()).hexdigest()
    manifest = {
        "corpus": "messy_docs_v1",
        "seed": SEED,
        "n_pages": N_PAGES,
        "segment_classes": SEGMENT_CLASSES,
        "n_segments": sum(len(p["segments"]) for p in corpus),
        "page_checksums": {str(p["page_id"]): p["checksum"] for p in corpus},
        "jsonl_sha256": suite_sha,
    }
    with open(os.path.join(outdir, "messy_docs_v1_manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2)

    print(f"wrote {jsonl_path}  ({manifest['n_segments']} segments)")
    print(f"wrote {npz_path}  ({N_PAGES} page images)")
    print(f"jsonl sha256: {suite_sha}")
    return corpus, manifest


if __name__ == "__main__":
    main(os.path.dirname(os.path.abspath(__file__)) or ".")
