"""Descriptive relationship between donor-soil concentration and maize indicators."""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import t


ROOT = Path(__file__).resolve().parent
treatments = pd.read_csv(ROOT / "01_Tratamientos.csv")
growth = pd.read_csv(ROOT / "03_Maiz_Growth.csv")
spad = pd.read_csv(ROOT / "04_Maiz_Development_SPAD.csv")

# Restrict this comparison to the no-frass controls to isolate donor-soil level.
controls = treatments.loc[
    treatments["Planta"].eq("Maíz") & treatments["Frass MSN"].eq("1.Control")
]
sample_map = controls.melt(
    id_vars=["Concentración Suelo Donante %"],
    value_vars=[f"R{i}" for i in range(1, 7)],
    var_name="Replica_asignada", value_name="Plant_ID",
).dropna(subset=["Plant_ID"])
sample_map = sample_map.rename(
    columns={"Concentración Suelo Donante %": "Suelo_donante_pct", "Plant_ID": "ID"}
)
sample_map["Suelo_donante_pct"] = pd.to_numeric(
    sample_map["Suelo_donante_pct"], errors="coerce"
)

plant = sample_map.merge(
    growth[["ID", "Replica", "M1_height_cm", "M5_height_cm", "M5_collar_leaves", "M5_fungi"]],
    on="ID", how="left", validate="one_to_one",
).merge(
    spad[["ID", "SPAD_Leaf2_Average"]],
    on="ID", how="left", validate="one_to_one",
)
plant["replica_coincide"] = plant["Replica_asignada"].eq(plant["Replica"])

numeric_columns = [
    "M1_height_cm", "M5_height_cm", "M5_collar_leaves",
    "M5_fungi", "SPAD_Leaf2_Average",
]
for column in numeric_columns:
    plant[column] = pd.to_numeric(plant[column], errors="coerce")
plant["Crecimiento_M1_M5_cm"] = plant["M5_height_cm"] - plant["M1_height_cm"]


def mean_ci(values):
    values = pd.Series(values, dtype="float64").dropna().to_numpy()
    n = len(values)
    mean = float(np.mean(values)) if n else np.nan
    if n > 1:
        sd = float(np.std(values, ddof=1))
        half = float(t.ppf(0.975, n - 1) * sd / np.sqrt(n))
        return n, mean, mean - half, mean + half
    return n, mean, np.nan, np.nan


levels = [0, 2.5, 5, 10, 20, 100]
metrics = [
    ("Crecimiento M1–M5", "Crecimiento_M1_M5_cm", "Crecimiento (cm)"),
    ("SPAD hoja 2", "SPAD_Leaf2_Average", "Lectura SPAD promedio"),
    ("Hojas con collar en M5", "M5_collar_leaves", "Número de hojas"),
]
summary_rows = []
for soil_pct in levels:
    subset = plant.loc[plant["Suelo_donante_pct"].eq(soil_pct)]
    for metric_label, column, _ in metrics:
        n, mean, low, high = mean_ci(subset[column])
        summary_rows.append({
            "Suelo_donante_pct": soil_pct,
            "Indicador": metric_label,
            "n": n,
            "Promedio": mean,
            "IC95_inf": low,
            "IC95_sup": high,
        })
    fungi = subset["M5_fungi"].dropna()
    n = len(fungi)
    k = int(fungi.sum()) if n else 0
    proportion = k / n if n else np.nan
    if n:
        # Wilson 95% interval for a small-sample proportion.
        z = 1.959963984540054
        denom = 1 + z * z / n
        center = (proportion + z * z / (2 * n)) / denom
        half = z * np.sqrt(proportion * (1 - proportion) / n + z * z / (4 * n * n)) / denom
        low = min(proportion, max(0, center - half)) * 100
        high = max(proportion, min(1, center + half)) * 100
    else:
        low, high = np.nan, np.nan
    summary_rows.append({
        "Suelo_donante_pct": soil_pct,
        "Indicador": "Hongos visibles en M5",
        "n": n,
        "Promedio": proportion * 100 if n else np.nan,
        "IC95_inf": low,
        "IC95_sup": high,
    })

summary = pd.DataFrame(summary_rows)
summary.to_csv(ROOT / "relacion_suelo_salud_maiz.csv", index=False, encoding="utf-8-sig")

fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharex=True)
axes = axes.flatten()
x = np.arange(len(levels))
labels = [f"{v:g}%" for v in levels]
plot_specs = [
    ("Crecimiento M1–M5", "Crecimiento_M1_M5_cm", "Crecimiento (cm)", "#2C7FB8", False),
    ("SPAD hoja 2", "SPAD_Leaf2_Average", "Lectura SPAD promedio", "#5A8F42", False),
    ("Hojas con collar en M5", "M5_collar_leaves", "Número de hojas", "#A66A21", False),
    ("Hongos visibles en M5", "M5_fungi", "Plantas con hongos visibles (%)", "#8C5AA7", True),
]

for ax, (title, column, ylabel, color, is_proportion) in zip(axes, plot_specs):
    means, lows, highs, ns = [], [], [], []
    for soil_pct in levels:
        subset = plant.loc[plant["Suelo_donante_pct"].eq(soil_pct), column].dropna()
        n = len(subset)
        ns.append(n)
        if is_proportion:
            k = int(subset.sum()) if n else 0
            p = k / n if n else np.nan
            mean = 100 * p if n else np.nan
            if n:
                z = 1.959963984540054
                denom = 1 + z * z / n
                center = (p + z * z / (2 * n)) / denom
                half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
                low = min(p, max(0, center - half)) * 100
                high = max(p, min(1, center + half)) * 100
            else:
                low = high = np.nan
        else:
            n, mean, low, high = mean_ci(subset)
        means.append(mean)
        lows.append(low)
        highs.append(high)

    means = np.asarray(means, dtype=float)
    lows = np.asarray(lows, dtype=float)
    highs = np.asarray(highs, dtype=float)
    valid = np.isfinite(means) & np.isfinite(lows) & np.isfinite(highs)
    if valid.any():
        ax.errorbar(
            x[valid], means[valid],
            yerr=np.vstack([means[valid] - lows[valid], highs[valid] - means[valid]]),
            fmt="o", color=color, ecolor="#666666", capsize=3,
            markersize=5, linewidth=1.6,
        )
    ax.set_title(title, loc="left", fontsize=11, weight="bold")
    ax.set_ylabel(ylabel, fontsize=9)
    ax.set_xticks(x, labels)
    ax.grid(axis="y", color="#E5E5E5", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.text(
        0.99, 0.98, "n=" + "/".join(str(n) for n in ns),
        ha="right", va="top", transform=ax.transAxes, fontsize=7.5, color="#555555",
    )
    if is_proportion:
        ax.set_ylim(0, 100)

for ax in axes:
    ax.set_xlabel("Concentración de suelo donante", fontsize=9)

fig.suptitle(
    "Suelo donante y estado de la planta de maíz",
    x=0.07, y=0.98, ha="left", fontsize=15, weight="bold",
)
fig.text(
    0.07, 0.93,
    "Solo controles sin frass para comparar el suelo donante. Puntos: promedio; barras: IC 95%.",
    ha="left", fontsize=9.5,
)
fig.text(
    0.07, 0.025,
    "SPAD: lectura promedio de hoja 2. Hongos: presencia visible en M5, no diagnóstico de enfermedad. "
    "El archivo contiene la proporción de suelo donante, no análisis directos de pH, nutrientes ni microbiota del suelo.",
    ha="left", fontsize=8.2,
)
fig.tight_layout(rect=[0.04, 0.07, 0.99, 0.91])
fig.savefig(ROOT / "grafico_suelo_salud_planta.png", dpi=180, bbox_inches="tight")
plt.close(fig)

print(f"Muestras control asignadas: {len(plant)}; IDs alineados R1-R6: {int(plant['replica_coincide'].sum())}")
print("Indicadores: cambio de altura M1-M5, SPAD hoja 2, hojas con collar y hongos visibles M5.")
print("Archivos: grafico_suelo_salud_planta.png, relacion_suelo_salud_maiz.csv")
