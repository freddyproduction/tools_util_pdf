import os
import re
from PyPDF2 import PdfMerger

def estrai_numero(nome_file):
    """
    Estrae il numero iniziale da un nome file (es. '01_file.pdf' → 1).
    Se non c'è numero iniziale ritorna un valore grande per metterlo in fondo.
    """
    match = re.match(r"(\d+)", nome_file)
    return int(match.group(1)) if match else float('inf')

def unisci_pdf_da_cartella(cartella, output):
    merger = PdfMerger()
    
    # Prende solo i PDF
    pdf_files = [f for f in os.listdir(cartella) if f.lower().endswith(".pdf")]

    # Ordina per numero iniziale trovato nel nome
    pdf_files.sort(key=estrai_numero)

    print("Ordine dei file uniti:")
    for pdf in pdf_files:
        print(f" - {pdf}")
        merger.append(os.path.join(cartella, pdf))
    
    merger.write(output)
    merger.close()
    print(f"\n✅ PDF finale salvato come: {output}")

if __name__ == "__main__":
    cartella_input = input("Inserisci il percorso della cartella con i PDF: ").strip()
    output_file = input("Nome del file di output (es. unito.pdf): ").strip()

    if not output_file.lower().endswith(".pdf"):
        output_file += ".pdf"

    unisci_pdf_da_cartella(cartella_input, output_file)