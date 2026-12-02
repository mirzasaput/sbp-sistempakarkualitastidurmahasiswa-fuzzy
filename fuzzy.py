"""Model Sugeno orde nol untuk demonstrasi akademik, versi 1.0.

Seluruh batas, bobot, dan konsekuen merupakan asumsi rancangan;
belum dikalibrasi terhadap pakar atau instrumen klinis.
"""
from dataclasses import dataclass, asdict
from itertools import product
from math import isfinite

MODEL_VERSION = "1.0-demo"
VARIABLES = {
    "durasi": {"label": "Durasi tidur", "unit": "jam", "range": (0, 14), "weight": 0.35,
               "sets": {"Pendek": (0, 0, 5, 7), "Cukup": (5, 7, 9, 11), "Panjang": (9, 11, 14, 14)},
               "severity": {"Pendek": 2, "Cukup": 0, "Panjang": 1}},
    "latensi": {"label": "Latensi tidur", "unit": "menit", "range": (0, 120), "weight": 0.25,
                "sets": {"Cepat": (0, 0, 15, 30), "Sedang": (15, 30, 45, 60), "Lama": (45, 60, 120, 120)},
                "severity": {"Cepat": 0, "Sedang": 1, "Lama": 2}},
    "terbangun": {"label": "Terbangun malam", "unit": "kali/malam", "range": (0, 10), "weight": 0.20,
                  "sets": {"Jarang": (0, 0, 0, 2), "Sedang": (0, 2, 3, 5), "Sering": (3, 5, 10, 10)},
                  "severity": {"Jarang": 0, "Sedang": 1, "Sering": 2}},
    "kantuk": {"label": "Gangguan/kantuk siang", "unit": "skala 0–10", "range": (0, 10), "weight": 0.20,
               "sets": {"Ringan": (0, 0, 2, 4), "Sedang": (2, 4, 6, 8), "Berat": (6, 8, 10, 10)},
               "severity": {"Ringan": 0, "Sedang": 1, "Berat": 2}},
}


def trapezoid(x, a, b, c, d):
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if x < b:
        return (x - a) / (b - a)
    return (d - x) / (d - c)


def rule_base():
    rules = []
    for i, labels in enumerate(product(*(v["sets"] for v in VARIABLES.values())), 1):
        severity = sum(v["weight"] * v["severity"][label] for v, label in zip(VARIABLES.values(), labels))
        rules.append({"id": f"R{i:02}", "labels": labels, "z": round(100 - 50 * severity, 6)})
    return rules


@dataclass
class Assessment:
    inputs: dict
    score: float
    category: str
    memberships: dict
    active_rules: list
    numerator: float
    denominator: float
    model_version: str = MODEL_VERSION

    def to_dict(self):
        return asdict(self)


def category(score):
    return "Baik" if score >= 70 else "Sedang" if score >= 40 else "Buruk"


def evaluate(inputs):
    if set(inputs) != set(VARIABLES):
        raise ValueError("Isi tepat empat variabel: durasi, latensi, terbangun, kantuk.")
    values, memberships = {}, {}
    for key, spec in VARIABLES.items():
        value = inputs[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError(f"{spec['label']} harus berupa angka hingga.")
        low, high = spec["range"]
        if not low <= value <= high:
            raise ValueError(f"{spec['label']} harus berada pada {low}–{high}.")
        values[key] = float(value)
        memberships[key] = {label: trapezoid(value, *points) for label, points in spec["sets"].items()}
    active = []
    for rule in rule_base():
        alpha = min(memberships[key][label] for key, label in zip(VARIABLES, rule["labels"]))
        if alpha > 0:
            active.append({**rule, "alpha": alpha, "alpha_z": alpha * rule["z"]})
    denominator = sum(rule["alpha"] for rule in active)
    numerator = sum(rule["alpha_z"] for rule in active)
    if denominator <= 0:
        raise ValueError("Tidak ada aturan aktif; periksa cakupan himpunan fuzzy.")
    score = numerator / denominator
    return Assessment(values, score, category(score), memberships, active, numerator, denominator)
