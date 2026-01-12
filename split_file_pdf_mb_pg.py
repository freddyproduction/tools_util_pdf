import os
import re
from io import BytesIO
from typing import Optional

# Questo script ora supporta:
# 1) Split per dimensione massima (come prima)
# 2) Split per numero massimo di pagine (PDF)
# 3) Split combinato: ogni parte rispetta *sia* il limite di dimensione *sia* il limite di pagine.

try:
    # Preferisci la libreria moderna (pypdf). Fallback a PyPDF2.
    from pypdf import PdfReader, PdfWriter  # type: ignore
except Exception:  # pragma: no cover
    try:
        from PyPDF2 import PdfReader, PdfWriter  # type: ignore
    except Exception:  # pragma: no cover
        PdfReader = None  # type: ignore
        PdfWriter = None  # type: ignore


def clean_path(path: str) -> str:
    """
    Rimuove eventuali apici singoli o doppi dal percorso
    """
    path = path.strip()
    if (path.startswith("'") and path.endswith("'")) or (path.startswith('"') and path.endswith('"')):
        path = path[1:-1]
    return path


def parse_size(size_str: Optional[str]) -> Optional[int]:
    """
    Converte una stringa tipo '500MB' / '1GB' in byte.
    Se vuota -> None
    """
    if size_str is None:
        return None
    size_str = size_str.strip()
    if size_str == "":
        return None

    size_str = size_str.upper()
    match = re.match(r"([\d\.]+)\s*(MB|GB)", size_str)
    if not match:
        raise ValueError("Formato non valido. Usa ad esempio: 500MB oppure 1GB")

    value = float(match.group(1))
    unit = match.group(2)

    if unit == "MB":
        return int(value * 1024 * 1024)
    elif unit == "GB":
        return int(value * 1024 * 1024 * 1024)
    return None


def _writer_size_bytes(writer: "PdfWriter") -> int:
    """Calcola la dimensione in byte del PDF attualmente nel writer (in memoria)."""
    buff = BytesIO()
    writer.write(buff)
    return buff.tell()


def split_pdf(file_path: str, max_part_size: Optional[int], max_pages: Optional[int]) -> None:
    """Split di un PDF rispettando (se forniti) sia limite di dimensione che limite pagine.

    Regole:
    - Se max_pages è impostato, ogni parte avrà al massimo max_pages pagine.
    - Se max_part_size è impostato, la parte (PDF) cercherà di restare <= max_part_size.
    - Se entrambi sono impostati, vale la combinazione AND.
    """
    if PdfReader is None or PdfWriter is None:
        raise RuntimeError(
            "Manca una libreria PDF. Installa con: pip install pypdf (consigliato) oppure PyPDF2"
        )

    base_name = os.path.basename(file_path)
    name, ext = os.path.splitext(base_name)
    dir_name = os.path.dirname(file_path)

    reader = PdfReader(file_path)
    total_pages = len(reader.pages)
    if total_pages == 0:
        print("❌ Il PDF non contiene pagine.")
        return

    part_number = 1
    writer = PdfWriter()
    pages_in_part = 0

    def flush_part(current_writer: "PdfWriter", pn: int) -> None:
        if len(current_writer.pages) == 0:
            return
        out_name = f"{name}_PT{pn}{ext}"
        out_path = os.path.join(dir_name, out_name)
        with open(out_path, "wb") as f:
            current_writer.write(f)
        size_mb = os.path.getsize(out_path) / (1024 * 1024)
        print(f"Creato: {out_name} ({size_mb:.2f} MB) | pagine: {len(current_writer.pages)}")

    for i, page in enumerate(reader.pages, start=1):
        # 1) limite pagine (se raggiunto -> chiudi parte)
        if max_pages is not None and pages_in_part >= max_pages:
            flush_part(writer, part_number)
            part_number += 1
            writer = PdfWriter()
            pages_in_part = 0

        # 2) aggiungi pagina
        writer.add_page(page)
        pages_in_part += 1

        # 3) limite dimensione (se richiesto) -> se sfora, sposta l'ultima pagina nella parte successiva
        if max_part_size is not None:
            try:
                current_size = _writer_size_bytes(writer)
            except Exception:
                current_size = None

            if current_size is not None and current_size > max_part_size:
                if pages_in_part > 1:
                    last_page = writer.pages[-1]
                    new_writer = PdfWriter()
                    for p in writer.pages[:-1]:
                        new_writer.add_page(p)

                    flush_part(new_writer, part_number)
                    part_number += 1

                    writer = PdfWriter()
                    writer.add_page(last_page)
                    pages_in_part = 1
                else:
                    print(
                        f"⚠️ Attenzione: la pagina {i} da sola supera il limite di dimensione impostato. "
                        "Verrà salvata comunque come parte singola."
                    )
                    flush_part(writer, part_number)
                    part_number += 1
                    writer = PdfWriter()
                    pages_in_part = 0

    # Flush finale
    flush_part(writer, part_number)


def split_file(file_path: str, max_part_size: int) -> None:
    """Split binario generico per dimensione (non PDF)."""
    base_name = os.path.basename(file_path)
    name, ext = os.path.splitext(base_name)
    dir_name = os.path.dirname(file_path)

    part_number = 1

    with open(file_path, "rb") as source:
        while True:
            chunk = source.read(max_part_size)
            if not chunk:
                break

            part_filename = f"{name}_PT{part_number}{ext}"
            part_path = os.path.join(dir_name, part_filename)

            with open(part_path, "wb") as part_file:
                part_file.write(chunk)

            print(f"Creato: {part_filename} ({len(chunk) / (1024 * 1024):.2f} MB)")
            part_number += 1


def main():
    print("=== FILE SPLITTER ===\n")

    raw_path = input("Percorso del file da spezzare: ")
    file_path = clean_path(raw_path)

    if not os.path.isfile(file_path):
        print("❌ File non trovato.")
        return

    size_input = input("Dimensione massima per parte (opzionale, es: 500MB, 1GB) [invio per saltare]: ")
    pages_input = input("Numero massimo di pagine per parte (solo PDF) [invio per saltare]: ")

    try:
        max_size = parse_size(size_input)
    except ValueError as e:
        print(f"❌ {e}")
        return

    max_pages = None
    pages_input = (pages_input or "").strip()
    if pages_input != "":
        try:
            max_pages = int(pages_input)
            if max_pages <= 0:
                raise ValueError
        except ValueError:
            print("❌ Numero pagine non valido. Inserisci un intero positivo.")
            return

    if max_size is None and max_pages is None:
        print("❌ Devi specificare almeno un limite: dimensione o pagine.")
        return

    _, ext = os.path.splitext(file_path)
    is_pdf = ext.lower() == ".pdf"

    print("\n⏳ Sto spezzando il file...\n")

    if is_pdf:
        try:
            split_pdf(file_path, max_size, max_pages)
        except Exception as e:
            print(f"❌ Errore nello split PDF: {e}")
            return
    else:
        if max_size is None:
            print("❌ Per file non-PDF serve il limite di dimensione (MB/GB).")
            return
        split_file(file_path, max_size)

    print("\n✅ Operazione completata.")


if __name__ == "__main__":
    main()