"""Efectos del frass y del suelo donante sobre el crecimiento de maíz."""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from plotnine import (
    aes,
    element_text,
    facet_wrap,
    geom_errorbar,
    geom_hline,
    geom_point,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_gradient2,
    scale_x_discrete,
    scale_y_discrete,
    theme,
    theme_minimal,
)
from scipy.stats import t, ttest_1samp


ROOT = Path(__file__).resolve().parent
TREATMENTS_FILE = ROOT / "01_Tratamientos.csv"
GROWTH_FILE = ROOT / "03_Maiz_Growth.csv"


def holm_adjust(p_values):
    """Holm family-wise correction, preserving NaN values."""
    values = np.asarray(p_values, dtype=float)
    adjusted = np.full(values.shape, np.nan)
    valid = np.flatnonzero(np.isfinite(values))
    if not len(valid):
        return adjusted
    order = valid[np.argsort(values[valid])]
    running_max = 0.0
    m = len(order)
    for rank, idx in enumerate(order):
        running_max = max(running_max, (m - rank) * values[idx])
        adjusted[idx] = min(1.0, running_max)
    return adjusted


def paired_summary(differences):
    """Summary/CI/test for one observation per R1-R6 replicate block."""
    x = pd.Series(differences, dtype="float64").dropna().to_numpy()
    n = len(x)
    mean = float(np.mean(x)) if n else np.nan
    sd = float(np.std(x, ddof=1)) if n > 1 else np.nan
    if n > 1:
        half_width = float(t.ppf(0.975, n - 1) * sd / np.sqrt(n))
        low, high = mean - half_width, mean + half_width
        if sd == 0:
            p_value = 0.0 if mean != 0 else 1.0
        else:
            p_value = float(ttest_1samp(x, popmean=0).pvalue)
    else:
        low, high, p_value = np.nan, np.nan, np.nan
    return {
        "n_pares": n,
        "efecto_promedio_cm": mean,
        "DE_diferencias_cm": sd,
        "IC95_inf_cm": low,
        "IC95_sup_cm": high,
        "p": p_value,
    }


# Read and normalize the maize treatment design.
treatments = pd.read_csv(TREATMENTS_FILE)
growth = pd.read_csv(GROWTH_FILE)
maize = treatments.loc[treatments["Planta"].eq("Maíz")].copy()
replicate_columns = [f"R{i}" for i in range(1, 7)]
sample_map = maize.melt(
    id_vars=[
        "ID", "Concentración Suelo Donante %", "Frass MSN",
        "Concentración Frass %", "Réplicas", "g por muestra",
        "g Suelo Preparado", "g Suelo Preparado Reps", "g Frass",
        "g Frass Reps", "g Suelo Receptor", "g Suelo Donante",
        "Observaciones",
    ],
    value_vars=replicate_columns,
    var_name="Replica_asignada",
    value_name="ID_muestra",
).dropna(subset=["ID_muestra"])
sample_map = sample_map.rename(
    columns={
        "ID": "ID_tratamiento",
        "Concentración Suelo Donante %": "Suelo_donante_pct",
        "Concentración Frass %": "Frass_pct",
        "g por muestra": "g_por_muestra",
        "g Suelo Preparado": "g_suelo_preparado",
        "g Suelo Preparado Reps": "g_suelo_preparado_6rep",
        "g Frass": "g_frass",
        "g Frass Reps": "g_frass_6rep",
        "g Suelo Receptor": "g_suelo_receptor_6rep",
        "g Suelo Donante": "g_suelo_donante_6rep",
        "Observaciones": "nota_cantidad",
    }
)
sample_map["Replica"] = sample_map["Replica_asignada"]
sample_map["Tipo_frass"] = sample_map["Frass MSN"].str.replace(
    r"^\d+\.", "", regex=True
).replace({"Seco": "Seco (65 °C)"})

numeric_columns = [
    "Suelo_donante_pct", "Frass_pct", "Réplicas", "g_por_muestra",
    "g_suelo_preparado", "g_suelo_preparado_6rep", "g_frass",
    "g_frass_6rep", "g_suelo_receptor_6rep", "g_suelo_donante_6rep",
]
for column in numeric_columns:
    sample_map[column] = pd.to_numeric(sample_map[column], errors="coerce")

# Audit joins, treatment allocation, replication, and material quantities.
growth_ids = growth["ID"].astype(str)
assigned_ids = sample_map["ID_muestra"].astype(str)
sample_map["masa_total_calculada_g"] = (
    sample_map["g_suelo_preparado"] + sample_map["g_frass"]
)
sample_map["masa_total_seis_g"] = (
    sample_map["g_suelo_preparado_6rep"] + sample_map["g_frass_6rep"]
)
sample_map["componentes_suelo_coinciden"] = np.isclose(
    sample_map["g_suelo_receptor_6rep"] + sample_map["g_suelo_donante_6rep"],
    sample_map["g_suelo_preparado_6rep"],
)
sample_map["masa_coincide_con_plan_g"] = np.isclose(
    sample_map["masa_total_calculada_g"], sample_map["g_por_muestra"]
)
sample_map["frass_pct_recalculado"] = (
    sample_map["g_frass"] / sample_map["masa_total_calculada_g"] * 100
)
sample_map["frass_pct_coincide"] = np.isclose(
    sample_map["frass_pct_recalculado"], sample_map["Frass_pct"]
)
sample_map["protocolo_masa"] = np.where(
    np.isclose(sample_map["masa_total_calculada_g"], 100),
    "100 g por planta",
    np.where(
        np.isclose(sample_map["masa_total_calculada_g"], 50),
        "50 g por planta; frass al 100%",
        "Revisar masa",
    ),
)

unique_growth_ids = set(growth_ids)
unique_assigned_ids = set(assigned_ids)
replicate_alignment = (
    sample_map[["ID_muestra", "Replica_asignada"]]
    .merge(growth[["ID", "Replica"]], left_on="ID_muestra", right_on="ID", how="left")
)
core = sample_map.loc[
    sample_map["Frass MSN"].ne("1.Control")
    & sample_map["Frass_pct"].isin([1, 2, 5, 10, 20])
    & sample_map["Suelo_donante_pct"].isin([0, 2.5, 5, 10, 20])
].copy()
core_cells = core[["Suelo_donante_pct", "Tipo_frass", "Frass_pct"]].drop_duplicates()
controls = sample_map.loc[sample_map["Frass MSN"].eq("1.Control")].copy()
control_soil_levels = set(controls["Suelo_donante_pct"].dropna().astype(float))
core_soil_levels = set(core["Suelo_donante_pct"].dropna().astype(float))
control_lookup_ok = core_soil_levels.issubset(control_soil_levels)

audit = [
    ("Tratamientos de maíz", len(maize), "84 condiciones en la hoja de diseño"),
    ("Plantas asignadas", len(sample_map), "84 condiciones × 6 réplicas"),
    ("IDs de planta únicos en asignación", assigned_ids.nunique(), "Sin IDs repetidos"),
    ("IDs de crecimiento únicos", growth_ids.nunique(), "Una fila por ID de planta"),
    ("IDs de asignación presentes en crecimiento", len(set(assigned_ids) & unique_growth_ids), "Todos deben empatar"),
    ("IDs de crecimiento sin tratamiento", len(unique_growth_ids - unique_assigned_ids), "Debe ser cero"),
    ("IDs de tratamiento sin crecimiento", len(unique_assigned_ids - unique_growth_ids), "Debe ser cero"),
    ("Alineación de réplica R1-R6", int((replicate_alignment["Replica_asignada"] == replicate_alignment["Replica"]).sum()), "Debe ser igual a plantas asignadas"),
    ("Celdas factoriales completas 1–20%", len(core_cells), "Se esperaban 5 suelos × 3 tipos × 5 dosis = 75"),
    ("Celdas factoriales con control de suelo", "Sí" if control_lookup_ok else "No", "Cada suelo del bloque tiene control 0% frass"),
    ("Muestras cuya masa coincide con g por muestra", int(sample_map["masa_coincide_con_plan_g"].sum()), "g suelo preparado + g frass"),
    ("Muestras con componentes de suelo reconciliados", int(sample_map["componentes_suelo_coinciden"].sum()), "Suelo receptor + donante = suelo preparado (6 réplicas)"),
    ("Muestras cuya concentración de frass coincide", int(sample_map["frass_pct_coincide"].sum()), "Frass / masa total calculada"),
    ("Muestras de 100 g", int(np.isclose(sample_map["masa_total_calculada_g"], 100).sum()), "Incluye controles y factorial 1–20%"),
    ("Muestras de 50 g", int(np.isclose(sample_map["masa_total_calculada_g"], 50).sum()), "Frass al 100%; anotado por alta densidad"),
]

# Plant growth is the measured change from M1 to M5 for the same plant.
height = growth[["ID", "M1_height_cm", "M5_height_cm"]].copy()
height["M1_height_cm"] = pd.to_numeric(height["M1_height_cm"], errors="coerce")
height["M5_height_cm"] = pd.to_numeric(height["M5_height_cm"], errors="coerce")
height["Crecimiento_M1_M5_cm"] = height["M5_height_cm"] - height["M1_height_cm"]
observations = height.merge(sample_map, left_on="ID", right_on="ID_muestra", how="inner")
observations = observations.dropna(subset=["Crecimiento_M1_M5_cm"])
audit.extend([
    ("Plantas con M1 y M5 disponibles", observations["ID"].nunique(), "Solo pares completos entran al análisis de crecimiento"),
    ("Mediciones M1–M5 faltantes", int(504 - observations["ID"].nunique()), "No se imputaron valores faltantes"),
    ("Plantas asignadas a frass 100%", int(sample_map["Frass_pct"].eq(100).sum()), "18 plantas en las tres condiciones"),
    ("Plantas de frass 100% con M1–M5 completos", int(observations["Frass_pct"].eq(100).sum()), "No se puede estimar crecimiento en esa concentración"),
])

# Core factorial effects: within each R block, treatment growth minus the
# growth of the 0%-frass control with the same donor-soil concentration.
effect_rows = []
for cell in core_cells.sort_values(
    ["Suelo_donante_pct", "Tipo_frass", "Frass_pct"]
).itertuples(index=False):
    soil_pct, frass_type, frass_pct = cell
    treated = observations.loc[
        observations["Suelo_donante_pct"].eq(soil_pct)
        & observations["Tipo_frass"].eq(frass_type)
        & observations["Frass_pct"].eq(frass_pct),
        ["Replica", "Crecimiento_M1_M5_cm"],
    ].rename(columns={"Crecimiento_M1_M5_cm": "crecimiento_tratamiento_cm"})
    control = observations.loc[
        observations["Suelo_donante_pct"].eq(soil_pct)
        & observations["Frass MSN"].eq("1.Control"),
        ["Replica", "Crecimiento_M1_M5_cm"],
    ].rename(columns={"Crecimiento_M1_M5_cm": "crecimiento_control_cm"})
    paired = treated.merge(control, on="Replica", how="inner")
    stats = paired_summary(
        paired["crecimiento_tratamiento_cm"] - paired["crecimiento_control_cm"]
    )
    effect_rows.append({
        "Suelo_donante_pct": soil_pct,
        "Tipo_frass": frass_type,
        "Frass_pct": frass_pct,
        "masa_g_por_planta": 100,
        "crecimiento_promedio_tratamiento_cm": paired["crecimiento_tratamiento_cm"].mean(),
        "crecimiento_promedio_control_cm": paired["crecimiento_control_cm"].mean(),
        "comparacion": "Tratamiento menos control con mismo suelo donante, dentro de R1-R6",
        **stats,
    })
effects = pd.DataFrame(effect_rows)
effects["p_Holm_75_comparaciones"] = holm_adjust(effects["p"].to_numpy())
effects.to_csv(ROOT / "efectos_tratamiento_factorial.csv", index=False, encoding="utf-8-sig")

# Donor-soil effect inside the no-frass controls, paired to the 0%-donor control.
soil_effect_rows = []
zero_soil_control = observations.loc[
    observations["Suelo_donante_pct"].eq(0)
    & observations["Frass MSN"].eq("1.Control"),
    ["Replica", "Crecimiento_M1_M5_cm"],
].rename(columns={"Crecimiento_M1_M5_cm": "crecimiento_control_suelo_0_cm"})
for soil_pct in sorted(control_soil_levels):
    soil_control = observations.loc[
        observations["Suelo_donante_pct"].eq(soil_pct)
        & observations["Frass MSN"].eq("1.Control"),
        ["Replica", "Crecimiento_M1_M5_cm"],
    ].rename(columns={"Crecimiento_M1_M5_cm": "crecimiento_control_suelo_cm"})
    paired = soil_control.merge(zero_soil_control, on="Replica", how="inner")
    stats = paired_summary(
        paired["crecimiento_control_suelo_cm"] - paired["crecimiento_control_suelo_0_cm"]
    )
    soil_effect_rows.append({
        "Suelo_donante_pct": soil_pct,
        "crecimiento_promedio_control_cm": paired["crecimiento_control_suelo_cm"].mean(),
        "crecimiento_promedio_control_suelo_0_pct_cm": paired["crecimiento_control_suelo_0_cm"].mean(),
        "comparacion": "Control con suelo donante menos control con 0% suelo donante, dentro de R1-R6",
        **stats,
    })
soil_effects = pd.DataFrame(soil_effect_rows)
soil_effects["p_Holm_5_comparaciones"] = holm_adjust(soil_effects["p"].to_numpy())
soil_effects.to_csv(ROOT / "efecto_suelo_donante_control.csv", index=False, encoding="utf-8-sig")

# The 100% frass arm is shown separately because it uses 50 g rather than 100 g.
full_frass_rows = []
for frass_type in ["Húmedo", "Seco (65 °C)", "Autoclavado"]:
    treated = observations.loc[
        observations["Suelo_donante_pct"].eq(0)
        & observations["Tipo_frass"].eq(frass_type)
        & observations["Frass_pct"].eq(100),
        ["Replica", "Crecimiento_M1_M5_cm"],
    ].rename(columns={"Crecimiento_M1_M5_cm": "crecimiento_frass_100_cm"})
    control = observations.loc[
        observations["Suelo_donante_pct"].eq(0)
        & observations["Frass MSN"].eq("1.Control"),
        ["Replica", "Crecimiento_M1_M5_cm"],
    ].rename(columns={"Crecimiento_M1_M5_cm": "crecimiento_control_cm"})
    paired = treated.merge(control, on="Replica", how="inner")
    stats = paired_summary(
        paired["crecimiento_frass_100_cm"] - paired["crecimiento_control_cm"]
    )
    full_frass_rows.append({
        "Suelo_donante_pct": 0,
        "Tipo_frass": frass_type,
        "Frass_pct": 100,
        "masa_tratamiento_g_por_planta": 50,
        "masa_control_g_por_planta": 100,
        "estado": "Sin pares completos M1–M5; efecto no estimable" if len(paired) == 0 else "Exploratorio; masa distinta",
        "comparacion": "Exploratoria: 100% frass (50 g) menos control 0% frass (100 g), dentro de R1-R6",
        **stats,
    })
full_frass = pd.DataFrame(full_frass_rows)
full_frass.to_csv(ROOT / "frass_100_disponibilidad.csv", index=False, encoding="utf-8-sig")

# Row-level audit for traceability of each treatment cell's IDs and quantities.
design_audit = (
    sample_map.drop_duplicates("ID_tratamiento")[
        [
            "ID_tratamiento", "Suelo_donante_pct", "Tipo_frass", "Frass_pct",
            "Réplicas", "g_por_muestra", "masa_total_calculada_g",
            "masa_coincide_con_plan_g", "frass_pct_coincide",
            "componentes_suelo_coinciden", "protocolo_masa", "nota_cantidad",
        ]
    ]
)
replicate_counts = sample_map.groupby("ID_tratamiento")["ID_muestra"].nunique()
design_audit["replicas_ID_unicos"] = design_audit["ID_tratamiento"].map(replicate_counts)
design_audit["control_de_mismo_suelo_presente"] = design_audit["Suelo_donante_pct"].map(
    lambda x: x in control_soil_levels
)
design_audit.to_csv(ROOT / "auditoria_diseno_maiz.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(audit, columns=["Revision", "Resultado", "Criterio o detalle"]).to_csv(
    ROOT / "auditoria_resumen_maiz.csv", index=False, encoding="utf-8-sig"
)

# Main effect heatmap: every cell is a paired growth difference against its
# corresponding 0%-frass control. The three panels expose frass type.
soil_order = [0, 2.5, 5, 10, 20]
frass_order = [1, 2, 5, 10, 20]
effects["Suelo_panel"] = pd.Categorical(
    effects["Suelo_donante_pct"].astype(float),
    categories=soil_order[::-1], ordered=True,
)
effects["Frass_panel"] = pd.Categorical(
    effects["Frass_pct"].astype(float), categories=frass_order, ordered=True
)
effects["Tipo_frass"] = pd.Categorical(
    effects["Tipo_frass"],
    categories=["Húmedo", "Seco (65 °C)", "Autoclavado"],
    ordered=True,
)
effects["Efecto_etiqueta"] = effects.apply(
    lambda row: f"{row['efecto_promedio_cm']:+.1f} cm\n(n={int(row['n_pares'])})"
    if pd.notna(row["efecto_promedio_cm"]) else "sin datos",
    axis=1,
)
heatmap = (
    ggplot(effects, aes(x="Frass_panel", y="Suelo_panel", fill="efecto_promedio_cm"))
    + geom_tile(color="white", size=0.6)
    + geom_text(aes(label="Efecto_etiqueta"), size=7.4, color="#202020")
    + facet_wrap("~Tipo_frass", nrow=1)
    + scale_x_discrete(limits=frass_order, labels={v: f"{v}%" for v in frass_order})
    + scale_y_discrete(
        limits=soil_order[::-1],
        labels={v: f"{v:g}%" for v in soil_order},
    )
    + scale_fill_gradient2(
        low="#B64A4A", mid="#F7F7F7", high="#2C7FB8", midpoint=0,
        name="Diferencia vs.\ncontrol (cm)",
    )
    + labs(
        title="Efecto de los tratamientos de frass en el crecimiento del maíz",
        subtitle="Cambio de altura M1–M5 frente al control con el mismo suelo donante",
        x="Concentración de frass", y="Suelo donante",
        caption="Cada celda muestra la diferencia promedio (cm) y el número de pares R1–R6. Azul: mayor que el control; rojo: menor. El frass al 100% se excluye: 18 plantas sin pares completos M1–M5; además, se usaron 50 g por planta.",
    )
    + theme_minimal(base_size=11)
    + theme(
        figure_size=(13, 6.2), legend_position="right",
        plot_title=element_text(weight="bold"),
        axis_text_x=element_text(rotation=0),
        panel_grid=element_text(color="white"),
    )
)
heatmap.save(ROOT / "efectos_tratamiento_maiz.png", dpi=180, verbose=False)

# Donor-soil transplant effect among controls, relative to the 0%-donor control.
soil_effects["Suelo_panel"] = pd.Categorical(
    soil_effects["Suelo_donante_pct"].astype(float),
    categories=[0, 2.5, 5, 10, 20, 100], ordered=True,
)
soil_effects["Etiqueta_n"] = soil_effects["n_pares"].map(lambda n: f"n={int(n)}")
soil_plot = (
    ggplot(soil_effects, aes(x="Suelo_panel", y="efecto_promedio_cm"))
    + geom_hline(yintercept=0, linetype="dashed", color="#666666")
    + geom_errorbar(aes(ymin="IC95_inf_cm", ymax="IC95_sup_cm"), width=0.16, color="#555555")
    + geom_point(size=2.8, color="#2C7FB8")
    + geom_text(aes(label="Etiqueta_n"), nudge_y=0.7, size=8, color="#444444")
    + scale_x_discrete(
        limits=[0, 2.5, 5, 10, 20, 100],
        labels={v: f"{v:g}%" for v in [0, 2.5, 5, 10, 20, 100]},
    )
    + labs(
        title="Crecimiento en los controles según suelo donante",
        subtitle="Diferencia de crecimiento frente al control con 0% de suelo donante",
        x="Concentración de suelo donante", y="Diferencia en crecimiento M1–M5 (cm)",
        caption="Puntos: diferencia promedio pareada por R1–R6. Barras: IC 95%.",
    )
    + theme_minimal(base_size=11)
    + theme(figure_size=(9, 5.5), plot_title=element_text(weight="bold"))
)
soil_plot.save(ROOT / "efecto_suelo_donante_control.png", dpi=180, verbose=False)

# The 100% frass dose has a 50 g sample mass and no complete M1-M5 records;
# its CSV retains that data-availability finding rather than drawing an empty chart.
full_frass["Tipo_panel"] = pd.Categorical(
    full_frass["Tipo_frass"],
    categories=["Húmedo", "Seco (65 °C)", "Autoclavado"], ordered=True,
)
full_frass["Etiqueta_n"] = full_frass["n_pares"].map(lambda n: f"n={int(n)}")

# One combined research figure: soil-donor control effect plus the three
# factorial heatmaps for frass type, dose, and donor-soil concentration.
fig = plt.figure(figsize=(17, 7.2))
grid = fig.add_gridspec(1, 4, width_ratios=[1.2, 1, 1, 1], wspace=0.38)
ax_soil = fig.add_subplot(grid[0, 0])
heat_axes = [fig.add_subplot(grid[0, i]) for i in range(1, 4)]

soil_order_for_plot = [100, 20, 10, 5, 2.5, 0]
soil_labels = [f"{v:g}%" for v in soil_order_for_plot]
soil_lookup = soil_effects.set_index("Suelo_donante_pct")
ypos = np.arange(len(soil_order_for_plot))
for y, soil_pct in zip(ypos, soil_order_for_plot):
    row = soil_lookup.loc[soil_pct]
    mean = row["efecto_promedio_cm"]
    low = row["IC95_inf_cm"]
    high = row["IC95_sup_cm"]
    ax_soil.errorbar(
        mean, y, xerr=[[mean - low], [high - mean]],
        fmt="o", color="#2C7FB8", ecolor="#666666", capsize=3,
        markersize=5, linewidth=1.1,
    )
    ax_soil.annotate(
        f"n={int(row['n_pares'])}", (mean, y), xytext=(4, 5),
        textcoords="offset points", fontsize=7, color="#444444",
    )
ax_soil.axvline(0, color="#555555", linestyle="--", linewidth=1)
ax_soil.set_yticks(ypos, soil_labels)
ax_soil.set_xlim(-15, 10)
ax_soil.invert_yaxis()
ax_soil.set_title("Suelo donante\nentre controles", fontsize=11, weight="bold")
ax_soil.set_xlabel("Δ crecimiento vs. control\ncon 0% suelo donante (cm)", fontsize=9)
ax_soil.set_ylabel("Suelo donante", fontsize=9)
ax_soil.grid(axis="x", color="#E5E5E5", linewidth=0.8)
ax_soil.set_axisbelow(True)

heat_frass_types = ["Húmedo", "Seco (65 °C)", "Autoclavado"]
heat_soil_order = [0, 2.5, 5, 10, 20]
heat_dose_order = [1, 2, 5, 10, 20]
shared_norm = TwoSlopeNorm(vmin=-35, vcenter=0, vmax=35)
last_image = None
for ax, frass_type in zip(heat_axes, heat_frass_types):
    subset = effects.loc[effects["Tipo_frass"].astype(str).eq(frass_type)]
    value_matrix = subset.pivot(
        index="Suelo_donante_pct", columns="Frass_pct", values="efecto_promedio_cm"
    ).reindex(index=heat_soil_order, columns=heat_dose_order)
    n_matrix = subset.pivot(
        index="Suelo_donante_pct", columns="Frass_pct", values="n_pares"
    ).reindex(index=heat_soil_order, columns=heat_dose_order)
    last_image = ax.imshow(
        value_matrix.to_numpy(dtype=float), cmap="RdBu", norm=shared_norm,
        aspect="auto", interpolation="nearest",
    )
    for row_idx, soil_pct in enumerate(heat_soil_order):
        for col_idx, dose in enumerate(heat_dose_order):
            value = value_matrix.loc[soil_pct, dose]
            n = n_matrix.loc[soil_pct, dose]
            if pd.notna(value):
                label_color = "white" if abs(value) >= 21 else "#222222"
                ax.text(
                    col_idx, row_idx, f"{value:+.1f}\n(n={int(n)})",
                    ha="center", va="center", fontsize=7.2, color=label_color,
                )
    ax.set_xticks(np.arange(len(heat_dose_order)), [f"{x}%" for x in heat_dose_order])
    ax.set_yticks(np.arange(len(heat_soil_order)), [f"{x:g}%" for x in heat_soil_order])
    ax.set_title(frass_type, fontsize=11, weight="bold")
    ax.set_xlabel("Frass", fontsize=9)
    ax.set_ylabel("Suelo donante", fontsize=9)
    ax.set_xticks(np.arange(-0.5, len(heat_dose_order), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(heat_soil_order), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", bottom=False, left=False)

fig.suptitle(
    "Efectos de tratamiento sobre el crecimiento del maíz",
    x=0.055, y=0.97, ha="left", fontsize=16, weight="bold",
)
fig.text(
    0.055, 0.915,
    "Cambio de altura M1–M5. Los efectos de frass se comparan con el control del mismo suelo donante.",
    ha="left", fontsize=10,
)
cbar_ax = fig.add_axes([0.945, 0.26, 0.012, 0.48])
cbar = fig.colorbar(last_image, cax=cbar_ax)
cbar.set_label("Diferencia vs. control (cm)", fontsize=9)
fig.text(
    0.055, 0.035,
    "Pares por réplica R1–R6; n indica pares completos. Azul: mayor crecimiento que el control; rojo: menor. "
    "El frass al 100% no es estimable: 18 plantas sin pares M1–M5 completos y muestra de 50 g.",
    ha="left", fontsize=8.5,
)
fig.subplots_adjust(left=0.055, right=0.93, top=0.84, bottom=0.17)
fig.savefig(ROOT / "grafico_efectos_tratamiento_unificado.png", dpi=180, bbox_inches="tight")
plt.close(fig)

print(f"IDs asignados y emparejados con crecimiento: {len(set(assigned_ids) & unique_growth_ids)}/{len(sample_map)}")
print(f"Celdas factoriales 1–20%: {len(core_cells)}; comparaciones con controles calculadas: {len(effects)}")
print(f"Pares completos M1–M5: {observations['ID'].nunique()}/504")
print("Gráfico unificado: grafico_efectos_tratamiento_unificado.png")
print("Gráficos por separado: efectos_tratamiento_maiz.png, efecto_suelo_donante_control.png")
print("         frass_100_disponibilidad.csv y tablas CSV de efectos/auditoría")
