"""Reproducible PDF editions of the public sample licenses."""
from pathlib import Path
from textwrap import wrap


SAMPLES = {
    "Click · BSD 3-Clause": "click-bsd.txt",
    "Charset Normalizer · MIT": "charset-mit.txt",
}


def sample_pages(name):
    text = (Path(__file__).with_name("samples") / SAMPLES[name]).read_text(encoding="utf-8")
    body, disclaimer = text.split("THIS SOFTWARE" if name.startswith("Click") else "THE SOFTWARE IS PROVIDED", 1)
    marker = "THIS SOFTWARE" if name.startswith("Click") else "THE SOFTWARE IS PROVIDED"
    return [body.strip(), marker + disclaimer.strip("\n")]


def sample_pdf(name):
    def escape(line):
        return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def stream(page):
        lines = [piece for line in page.splitlines() for piece in (wrap(line, 80, replace_whitespace=False) or [""])]
        commands = "\n".join(f"({escape(line)}) Tj T*" for line in lines)
        data = f"BT /F1 10 Tf 13 TL 42 745 Td\n{commands}\nET".encode("ascii")
        return f"<< /Length {len(data)} >>\nstream\n".encode() + data + b"\nendstream"

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [4 0 R 6 0 R] /Count 2 >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>",
    ]
    for number, page in zip((5, 7), sample_pages(name)):
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {number} 0 R >>".encode()
        )
        objects.append(stream(page))
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    start = len(pdf)
    records = "".join(f"{offset:010} 00000 n \n" for offset in offsets[1:])
    pdf.extend(
        f"xref\n0 {len(offsets)}\n0000000000 65535 f \n{records}"
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
    )
    return bytes(pdf)
