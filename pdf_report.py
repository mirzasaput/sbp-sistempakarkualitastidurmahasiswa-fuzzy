"""Create a printable report in memory without retaining questionnaire data."""
from datetime import datetime, timezone
import textwrap

import pymupdf

from fuzzy import VARIABLES


def build_pdf(result):
    """Return PDF bytes for the submitted assessment snapshot."""
    doc = pymupdf.open()
    ink = (0.09, 0.17, 0.28)
    teal = (0.06, 0.46, 0.43)
    page, y = None, 0

    def clean(value):
        return str(value).replace("–", "-").replace("≥", ">=").replace("≤", "<=")

    def new_page():
        nonlocal page, y
        page = doc.new_page(width=595, height=842)
        page.draw_rect((0, 0, 595, 88), color=None, fill=ink)
        page.insert_text((40, 38), "RUANG TIDUR", fontsize=20, fontname="hebo", color=(1, 1, 1))
        page.insert_text((40, 62), "Laporan simulasi kualitas tidur mahasiswa", fontsize=11, color=(1, 1, 1))
        y = 112

    def ensure(height):
        if y + height > 780:
            new_page()

    def paragraph(text, size=10, bold=False):
        nonlocal y
        # Conservative wrapping keeps each line inside the A4 content margins.
        for line in textwrap.wrap(clean(text), width=82 if size <= 10 else 62):
            ensure(size + 8)
            page.insert_text((40, y), line, fontsize=size, fontname="hebo" if bold else "helv", color=ink)
            y += size + 5
        y += 6

    def heading(text):
        ensure(60)
        paragraph(text, size=13, bold=True)

    def table(headers, rows, widths):
        nonlocal y

        def row(cells, header=False):
            nonlocal y
            height = 29
            x = 40
            for value, width in zip(cells, widths):
                page.draw_rect((x, y, x + width, y + height), color=(0.85, 0.89, 0.91),
                               fill=teal if header else (0.96, 0.98, 0.99), width=0.4)
                available = page.insert_textbox((x + 6, y + 7, x + width - 4, y + height), clean(value),
                                               fontsize=8, fontname="hebo" if header else "helv",
                                               color=(1, 1, 1) if header else ink)
                if available < 0:
                    raise ValueError("Teks tabel PDF melebihi ruang yang tersedia.")
                x += width
            y += height

        ensure(58)
        row(headers, True)
        for cells in rows:
            if y + 29 > 780:
                new_page()
                row(headers, True)
            row(cells)
        y += 15

    try:
        new_page()
        timestamp = datetime.fromisoformat(result["timestamp_utc"]).astimezone(timezone.utc)
        paragraph(f"Waktu analisis: {timestamp.strftime('%d-%m-%Y %H:%M:%S')} UTC")
        paragraph(f"Kelompok 6 / R7M | Model: {result['model_version']} | Sugeno orde nol")
        heading("Ringkasan hasil")
        table(["Skor kualitas tidur", "Kategori model", "Aturan aktif"],
              [[f"{result['score']:.2f} / 100", result["category"], str(len(result["active_rules"]))]], [180, 180, 155])
        paragraph("Kategori: Buruk jika skor < 40; Sedang jika 40 <= skor < 70; Baik jika skor >= 70. Kategori memakai skor penuh sebelum pembulatan tampilan.")
        heading("Jawaban kuesioner")
        table(["Variabel", "Nilai", "Satuan"],
              [[spec["label"], f"{result['inputs'][key]:g}", spec["unit"]] for key, spec in VARIABLES.items()], [255, 80, 180])
        paragraph("Periode jawaban: rata-rata 7 hari terakhir. Skala gangguan/kantuk siang: 0 = tidak mengganggu aktivitas; 5 = cukup mengganggu; 10 = sangat mengganggu.")
        heading("Perhitungan akhir")
        paragraph("AND = minimum derajat keanggotaan. Skor = jumlah(alpha x z) / jumlah(alpha).")
        paragraph(f"Skor = {result['numerator']:.6f} / {result['denominator']:.6f} = {result['score']:.6f}", bold=True)
        heading("Catatan simulasi")
        paragraph("Prototipe akademik. Batas himpunan fuzzy, bobot, konsekuen, dan ambang kategori masih merupakan asumsi implementasi awal. Parameter belum divalidasi pakar atau diuji secara klinis. Hasil bukan diagnosis medis, skor PSQI, probabilitas, atau persentase keyakinan.")
        new_page()
        heading("1. Fuzzifikasi")
        table(["Variabel", "Himpunan", "Keanggotaan (mu)"],
              [[VARIABLES[key]["label"], label, f"{value:.6f}"] for key, sets in result["memberships"].items() for label, value in sets.items()], [235, 130, 150])
        heading("2. Aturan aktif")
        paragraph("Urutan kondisi: Durasi / Latensi / Terbangun / Kantuk. Alpha adalah kekuatan aturan, sedangkan z adalah nilai konsekuen konstan.")
        table(["ID", "Kondisi aturan", "Alpha", "z", "Alpha x z"],
              [[r["id"], " / ".join(r["labels"]), f"{r['alpha']:.4f}", f"{r['z']:.4f}", f"{r['alpha_z']:.4f}"] for r in result["active_rules"]], [38, 264, 67, 67, 79])
        for i in range(len(doc)):
            footer_page = doc[i]
            footer_page.draw_line((40, 801), (555, 801), color=(0.85, 0.89, 0.91))
            footer_page.insert_text((40, 818), "Ruang Tidur | Simulasi akademik", fontsize=8, color=ink)
            footer_page.insert_text((470, 818), f"Halaman {i + 1} / {len(doc)}", fontsize=8, color=ink)
        doc.set_metadata({"title": "Laporan Simulasi Kualitas Tidur", "author": "Kelompok 6 - R7M"})
        return doc.tobytes(garbage=4, deflate=True)
    finally:
        doc.close()
