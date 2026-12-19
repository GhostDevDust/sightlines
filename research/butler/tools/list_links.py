"""List hyperlinks (URI annotations) in a PDF with their page numbers.

Usage: python -I list_links.py <in.pdf>
"""
import sys
import fitz  # PyMuPDF


def main():
    doc = fitz.open(sys.argv[1])
    for i in range(doc.page_count):
        for ln in doc[i].get_links():
            uri = ln.get("uri")
            if uri:
                print(f"PDF p.{i+1}: {uri}")


if __name__ == "__main__":
    main()
