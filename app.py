import csv
import io
import json
from datetime import datetime, timezone

import streamlit as st

from fuzzy import MODEL_VERSION, VARIABLES, evaluate, rule_base, trapezoid
from pdf_report import build_pdf

st.set_page_config(page_title="Ruang Tidur · Sistem Pakar Fuzzy", page_icon="🌙", layout="wide")
st.markdown("""<style>
.block-container {max-width:1160px;padding-top:2rem;}
h1 {letter-spacing:-1.5px;}
[data-testid="stMetric"] {background:white;border:1px solid #e1e8ef;border-radius:16px;padding:20px;}
.hero {background:linear-gradient(120deg,#102c49,#145f64);padding:32px;border-radius:22px;color:#fff;margin-bottom:24px;}
.hero h1,.hero p {color:white;}
.eyebrow {font-size:12px;letter-spacing:2px;color:#a9e3d9;}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🌙 Ruang Tidur")
    st.caption("Sistem pakar kualitas tidur mahasiswa")
    page = st.radio("Navigasi", ["Penilaian tidur", "Metode & aturan", "Tentang penelitian"])
    st.divider()
    st.write("**Kelompok 6 · R7M**")
    st.caption(f"Logika fuzzy Sugeno · {MODEL_VERSION}")
    st.info("Prototipe akademik. Parameter belum divalidasi pakar; hasil bukan diagnosis medis atau skor PSQI.")


def rule_rows(rules):
    return [{"Aturan": r["id"], **{VARIABLES[k]["label"]: label for k, label in zip(VARIABLES, r["labels"])},
             "z": r["z"], **({"α": r["alpha"], "α × z": r["alpha_z"]} if "alpha" in r else {})} for r in rules]


if page == "Penilaian tidur":
    st.markdown('<div class="hero"><div class="eyebrow">KENALI POLA ISTIRAHATMU</div><h1>Bagaimana kualitas tidurmu?</h1><p>Empat masukan sederhana, satu penilaian yang bisa ditelusuri.</p></div>', unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    col1.metric("01 · Isi", "4 variabel")
    col2.metric("02 · Proses", "81 aturan")
    col3.metric("03 · Pahami", "Skor 0–100")
    st.subheader("Ceritakan pola tidurmu")
    st.write("Gunakan perkiraan rata-rata selama 7 hari terakhir, termasuk tidur utama pada malam hari. Periode 7 hari merupakan pilihan rancangan kuesioner ini.")
    with st.form("assessment"):
        left, right = st.columns(2)
        with left:
            duration = st.number_input("Durasi tidur (jam/malam)", min_value=0.0, max_value=14.0, value=7.0, step=0.5, help="Perkiraan waktu benar-benar tidur, bukan lama berada di tempat tidur.")
            latency = st.number_input("Waktu hingga tertidur (menit)", min_value=0.0, max_value=120.0, value=20.0, step=5.0)
        with right:
            awakenings = st.number_input("Terbangun setelah tertidur (kali/malam)", min_value=0.0, max_value=10.0, value=1.0, step=0.5, help="Boleh desimal karena memakai rata-rata beberapa malam.")
            sleepiness = st.slider("Gangguan/kantuk siang (0–10)", min_value=0, max_value=10, value=3, help="0 = tidak mengganggu aktivitas; 5 = cukup mengganggu; 10 = sangat mengganggu. Skala demonstrasi, belum tervalidasi.")
        submitted = st.form_submit_button("Analisis kualitas tidur", type="primary", width="stretch")
    if submitted:
        assessment = evaluate({"durasi": duration, "latensi": latency, "terbangun": awakenings, "kantuk": sleepiness})
        st.session_state["result"] = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), **assessment.to_dict()}
    result = st.session_state.get("result")
    if result:
        st.divider()
        st.subheader("Hasil penilaian terakhir")
        st.caption("Hasil mengikuti input yang terakhir dikirim. Tekan Analisis setelah mengubah kuesioner.")
        a, b, c = st.columns(3)
        a.metric("Skor kualitas tidur", f"{result['score']:.2f} / 100")
        b.metric("Kategori model", result["category"])
        c.metric("Aturan aktif", str(len(result["active_rules"])))
        st.progress(min(1.0, result["score"] / 100))
        st.write("Skor lebih tinggi menunjukkan kualitas tidur lebih baik menurut asumsi model. Buruk: skor < 40 · Sedang: 40 ≤ skor < 70 · Baik: skor ≥ 70. Kategori dihitung dari skor penuh sebelum pembulatan.")
        st.info("Gunakan hasil sebagai bahan refleksi dan diskusi. Penilaian ini belum diuji kesesuaiannya dengan pakar atau kuesioner baku.")
        with st.expander("Lihat input dan proses perhitungan", expanded=True):
            st.dataframe([{"Variabel": spec["label"], "Nilai": result["inputs"][key], "Satuan": spec["unit"]} for key, spec in VARIABLES.items()], hide_index=True, width="stretch")
            st.markdown("**1. Fuzzifikasi** — derajat keanggotaan setiap input.")
            st.dataframe([{"Variabel": VARIABLES[key]["label"], "Himpunan": label, "μ": value} for key, sets in result["memberships"].items() for label, value in sets.items()], hide_index=True, width="stretch")
            st.markdown("**2. Inferensi** — AND memakai minimum; hanya aturan dengan α > 0 ditampilkan.")
            st.dataframe(rule_rows(result["active_rules"]), hide_index=True, width="stretch")
            st.markdown("**3. Defuzzifikasi** — rata-rata tertimbang Sugeno.")
            st.latex(r"Z = \frac{\sum_i \alpha_i z_i}{\sum_i \alpha_i}")
            st.code(f"Z = {result['numerator']:.6f} / {result['denominator']:.6f} = {result['score']:.6f}", language="text")
        st.download_button("Unduh hasil (PDF)", build_pdf(result), "hasil-tidur-fuzzy.pdf", "application/pdf", type="primary")
        with st.expander("Unduhan data mentah"):
            st.download_button("Unduh hasil lengkap (JSON)", json.dumps(result, ensure_ascii=False, indent=2), "hasil-tidur-fuzzy.json", "application/json")
        st.caption("Jawaban tersimpan hanya dalam sesi aplikasi ini, tanpa nama atau NPM. Unduhan disimpan pada perangkatmu.")

elif page == "Metode & aturan":
    st.title("Perhitungan yang transparan")
    st.write("Sugeno orde nol · operator AND minimum · defuzzifikasi rata-rata tertimbang")
    st.warning("Seluruh batas himpunan, bobot, skala kantuk, periode kuesioner, konsekuen, dan ambang kategori di bawah adalah asumsi implementasi awal. PDF hanya menentukan topik dan empat input, bukan parameter numeriknya.")
    st.subheader("1. Himpunan keanggotaan")
    st.write("Setiap himpunan memakai trapesium (a, b, c, d). Nilai μ = 1 pada b–c, naik linier pada a–b, dan turun linier pada c–d. a = b atau c = d membentuk bahu pada batas domain.")
    key = st.selectbox("Pilih variabel", list(VARIABLES), format_func=lambda k: VARIABLES[k]["label"])
    spec = VARIABLES[key]
    st.dataframe([{"Himpunan": label, "a": p[0], "b": p[1], "c": p[2], "d": p[3], "Keparahan": spec["severity"][label]} for label, p in spec["sets"].items()], hide_index=True, width="stretch")
    low, high = spec["range"]
    plot = [{"x": round(low + (high - low) * i / 140, 3), **{label: trapezoid(low + (high - low) * i / 140, *points) for label, points in spec["sets"].items()}} for i in range(141)]
    st.line_chart(plot, x="x", y=list(spec["sets"]), x_label=spec["unit"], y_label="Derajat keanggotaan μ")
    st.subheader("2. Basis pengetahuan: 81 kombinasi")
    st.write("Setiap input memiliki 3 himpunan; seluruh 3⁴ kombinasi tersedia. Konsekuen konstan setiap aturan dibentuk dari tingkat keparahan 0, 1, atau 2 dan bobot yang berjumlah 1.")
    st.latex(r"z_i = 100 - 50\,(0.35s_{durasi}+0.25s_{latensi}+0.20s_{terbangun}+0.20s_{kantuk})")
    st.write("Durasi Pendek/Cukup/Panjang diberi keparahan 2/0/1; variabel lainnya mengikuti urutan himpunan dari 0 hingga 2. Durasi panjang juga menurunkan skor menurut asumsi model.")
    rows = rule_rows(rule_base())
    st.dataframe(rows, hide_index=True, width="stretch")
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    st.download_button("Unduh 81 aturan (CSV)", output.getvalue().encode("utf-8-sig"), "basis-aturan.csv", "text/csv")
    st.subheader("3. Agregasi & kategori")
    st.latex(r"\alpha_i = \min(\mu_1,\mu_2,\mu_3,\mu_4),\qquad Z = \frac{\sum_i\alpha_i z_i}{\sum_i\alpha_i}")
    st.write("Skor < 40: Buruk; 40 ≤ skor < 70: Sedang; skor ≥ 70: Baik. Skor ini bukan persentase keyakinan atau probabilitas.")

else:
    st.title("Tentang penelitian")
    st.subheader("Sistem Pakar Penentuan Tingkat Kualitas Tidur Mahasiswa Menggunakan Metode Logika Fuzzy")
    st.write("Mata kuliah Sistem Berbasis Pengetahuan · Kelompok 6 · Kelas R7M")
    st.write("Studi kasus: penilaian kualitas tidur mahasiswa dari durasi, latensi, terbangun malam, dan gangguan/kantuk siang. Sistem menampilkan nilai, kategori, serta jejak aturan yang menghasilkan penilaian.")
    st.subheader("Status rancangan")
    st.write("Pemilihan Sugeno adalah keputusan implementasi awal, bukan ketentuan eksplisit formulir. Sistem masih perlu peninjauan parameter oleh pakar, pengumpulan data, dan uji kesesuaian terhadap penilaian pakar atau instrumen baku sebelum dipakai sebagai alat penilaian kesehatan.")
    st.subheader("Referensi awal dari formulir")
    st.caption("Daftar berikut disalin dari PDF rencana penelitian; parameter aplikasi belum diturunkan atau divalidasi dari artikel-artikel tersebut.")
    st.markdown("""
- Maulana & Al Idrus (2023). *Sistem Pakar Untuk Mengukur Tingkat Depresi Mahasiswa Menggunakan Metode Fuzzy Sugeno*. [Artikel](https://doi.org/10.58192/ocean.v2i1.667)
- Ang & Tey (2017). *An Artificial Intelligent Approach Using Fuzzy Logic for Sleep Quality Measurement*. [Artikel](https://ir.uitm.edu.my/id/eprint/39031/)
- Wijaya, Andersen & Surantha (2023). *Objective Sleep Quality Measurement based on Fuzzy Logic and Wearable Device*. [Artikel](https://doi.org/10.1016/j.procs.2023.10.627)
- Wardana dkk. (2022). *Sistem Pakar Fuzzy dengan Metode Sugeno untuk Diagnosa Penyakit Diabetes Mellitus*. [Artikel](https://eprints.unhasy.ac.id/199/88/Artikel%20Sistem%20Pakar%20Fuzzy.pdf)
""")
    st.subheader("Privasi")
    st.write("Aplikasi tidak meminta identitas mahasiswa, tidak memakai database, dan tidak menyimpan hasil ke berkas server. Hasil penilaian tersedia selama sesi browser; pengelola hosting tetap mengatur log dan kebijakan infrastrukturnya.")
