"""Extract per-page text from a PDF with explicit PDF page markers.

Usage: python -I extract_pages.py <in.pdf> <out.txt>
Writes "=== PDF PAGE n/N ===" before each page's text (1-based PDF index),
plus an image inventory line per page (count and pixel sizes) so figures can be located.
"""
import sys
import fitz  # PyMuPDF


def main():
    src, dst = sys.argv[1], sys.argv[2]
    doc = fitz.open(src)
    n = doc.page_count
    with open(dst, "w", encoding="utf-8") as out:
        for i in range(n):
            page = doc[i]
            imgs = page.get_images(full=True)
            sizes = []
            for im in imgs:
                try:
                    sizes.append(f"{im[2]}x{im[3]}")
                except Exception:
                    pass
            out.write(f"\n=== PDF PAGE {i+1}/{n} === images={len(imgs)} {' '.join(sizes)}\n")
            out.write(page.get_text("text"))
    print(f"{src}: {n} pages -> {dst}")


if __name__ == "__main__":
    main()
