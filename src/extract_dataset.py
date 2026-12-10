
"""Распаковка NEU-DET из parquet в дерево каталогов по классам."""
import io
import os
import csv
import pyarrow.parquet as pq
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARQUET = os.path.join(ROOT, "data", "raw", "neu.parquet")
IMAGES = os.path.join(ROOT, "data", "images")


def main() -> None:
    tbl = pq.read_table(PARQUET, columns=["image", "label", "filename", "label_str"])
    names = {c: tbl.column(c).to_pylist() for c in ["label", "filename", "label_str"]}
    imgs = tbl.column("image").to_pylist()
    rows = []
    for i, img in enumerate(imgs):
        label = names["label"][i]
        fname = names["filename"][i]
        lstr = names["label_str"][i]
        d = os.path.join(IMAGES, lstr)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, fname)
        if not os.path.exists(path):
            data = img["bytes"] if isinstance(img, dict) else img
            Image.open(io.BytesIO(data)).convert("L").save(path)
        rows.append({"file": os.path.relpath(path, ROOT).replace("\\", "/"),
                     "label": label, "class": lstr})
    with open(os.path.join(ROOT, "data", "meta.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["file", "label", "class"])
        w.writeheader()
        w.writerows(rows)
    print("images:", len(rows))
    from collections import Counter
    print(Counter(r["class"] for r in rows))


if __name__ == "__main__":
    main()
