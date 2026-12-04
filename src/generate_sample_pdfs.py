"""
Generates synthetic, made-up sample PDFs (paystub and W-2) in `samples/`
using pure Python (no external dependencies required).
"""

from pathlib import Path


def _write_simple_pdf(path: Path, lines: list[str]) -> None:
    """Writes a valid minimal PDF containing the given text lines."""
    stream_lines = ["BT", "/F1 11 Tf", "50 750 Td", "16 TL"]
    for i, line in enumerate(lines):
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if i == 0:
            stream_lines.append(f"({escaped}) Tj")
        else:
            stream_lines.append(f"T* ({escaped}) Tj")
    stream_lines.append("ET")
    stream_data = "\n".join(stream_lines).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1") + stream_data + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(pdf))


def generate_all() -> None:
    samples_dir = Path(__file__).resolve().parent.parent / "samples"
    _write_simple_pdf(
        samples_dir / "sample_paystub.pdf",
        [
            "ACME HEALTHCARE SYSTEMS - EARNINGS STATEMENT (SYNTHETIC)",
            "Employee: Jane Doe (Fictional)",
            "Occupation: Registered Nurse",
            "Pay Frequency: bi-weekly",
            "Pay Period Number: 10",
            "Gross Pay Per Period: 3300.00",
            "YTD Gross Pay: 33000.00",
        ],
    )
    _write_simple_pdf(
        samples_dir / "sample_w2.pdf",
        [
            "FORM W-2 WAGE AND TAX STATEMENT 2025 (SYNTHETIC)",
            "Employee: John Smith (Fictional)",
            "Occupation: Software Developer",
            "Box 1 Wages, tips, other comp: 132000.00",
        ],
    )


if __name__ == "__main__":
    generate_all()
    print("Generated synthetic PDFs in samples/")
