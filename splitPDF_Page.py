import os
from pypdf import PdfReader, PdfWriter

def clean_path(path: str) -> str:
    path = path.strip()
    if (path.startswith("'") and path.endswith("'")) or (path.startswith('"') and path.endswith('"')):
        path = path[1:-1]
    return path

def split_pdf_by_max_pages(pdf_path: str, max_pages: int):
    reader = PdfReader(pdf_path)
    total_pages = len(reader.pages)

    base = os.path.basename(pdf_path)
    name, _ = os.path.splitext(base)
    out_dir = os.path.dirname(pdf_path)

    part = 1
    for start in range(0, total_pages, max_pages):
        end = min(start + max_pages, total_pages)

        writer = PdfWriter()
        for i in range(start, end):
            writer.add_page(reader.pages[i])

        out_name = f"{name}_PT{part}_p{start+1}-{end}.pdf"
        out_path = os.path.join(out_dir, out_name)

        with open(out_path, "wb") as f:
            writer.write(f)

        print(f"Creato: {out_name} ({end - start} pagine)")
        part += 1

def main():
    print("=== PDF SPLITTER (solo max pagine) ===\n")

    pdf_path = clean_path(input("Percorso PDF: "))
    if not os.path.isfile(pdf_path):
        print("❌ File non trovato.")
        return

    try:
        max_pages = int(input("Pagine massime per parte (es: 20): ").strip())
        if max_pages <= 0:
            raise ValueError("deve essere > 0")
    except Exception as e:
        print(f"❌ Numero pagine non valido: {e}")
        return

    split_pdf_by_max_pages(pdf_path, max_pages)
    print("\n✅ Operazione completata.")

if __name__ == "__main__":
    main()