from pathlib import Path

import pandas as pd
from plotnine import (
    aes, element_text, geom_line, geom_point, ggplot, labs,
    scale_color_manual, scale_x_discrete, theme, theme_minimal,
)

ROOT = Path(__file__).resolve().parent
treatments = pd.read_csv(ROOT / "01_Tratamientos.csv")
growth = pd.read_csv(ROOT / "03_Maiz_Growth.csv")

# Vincula cada ID de planta de la hoja de crecimiento con su tratamiento.
replicate_columns = [f"R{i}" for i in range(1, 7)]
treatment_map = treatments.loc[treatments["Planta"].eq("Maíz")].melt(
    id_vars=["Planta", "Frass MSN"], value_vars=replicate_columns,
    var_name="Replicate", value_name="Plant_ID",
).dropna(subset=["Plant_ID"])
treatment_map = treatment_map.rename(columns={"Plant_ID": "ID"})
treatment_map["Tratamiento"] = treatment_map["Frass MSN"].str.replace(
    r"^\d+\.", "", regex=True
).replace({"Seco": "Tratado a 65 °C"})

# M6 aún está vacío; se incluyen las cinco mediciones que sí tienen datos.
fungus_columns = [f"M{i}_fungi" for i in range(1, 6)]
long_growth = growth.melt(
    id_vars=["ID"], value_vars=fungus_columns,
    var_name="Medición", value_name="Hongos",
).dropna(subset=["Hongos"])
long_growth["Medición"] = long_growth["Medición"].str.extract(r"(M\d+)")
long_growth["Hongos"] = pd.to_numeric(long_growth["Hongos"], errors="coerce")
long_growth = long_growth.dropna(subset=["Hongos"])
joined = long_growth.merge(treatment_map[["ID", "Tratamiento"]], on="ID", how="inner")

summary = joined.groupby(["Tratamiento", "Medición"], as_index=False).agg(
    Plantas_evaluadas=("Hongos", "size"), Plantas_con_hongos=("Hongos", "sum")
)
summary["Porcentaje_con_hongos"] = (
    summary["Plantas_con_hongos"] / summary["Plantas_evaluadas"] * 100
)
summary.to_csv(ROOT / "resumen_hongos.csv", index=False, encoding="utf-8-sig")

order = ["M1", "M2", "M3", "M4", "M5"]
summary["Medición"] = pd.Categorical(summary["Medición"], categories=order, ordered=True)
summary["Tratamiento"] = pd.Categorical(
    summary["Tratamiento"],
    categories=["Control", "Húmedo", "Tratado a 65 °C", "Autoclavado"],
    ordered=True,
)
chart = (
    ggplot(summary, aes(x="Medición", y="Porcentaje_con_hongos", color="Tratamiento", group="Tratamiento"))
    + geom_line(size=1.1)
    + geom_point(size=2.6)
    + scale_x_discrete(limits=order, labels={f"M{i}": f"Medición {i}" for i in range(1, 6)})
    + scale_color_manual(values={
        "Control": "#555555", "Húmedo": "#2A9D8F",
        "Tratado a 65 °C": "#E9A23B", "Autoclavado": "#6C63A8",
    })
    + labs(
        title="Presencia de hongos observada en maíz",
        subtitle="Porcentaje de plantas con hongos visibles por medición semanal",
        x="Medición", y="Plantas con hongos (%)", color="Tratamiento del frass",
        caption="Promedios descriptivos agrupados entre concentraciones de frass y porcentajes de suelo donante.",
    )
    + theme_minimal(base_size=12)
    + theme(figure_size=(10, 6), legend_position="bottom",
            plot_title=element_text(weight="bold"), axis_text_x=element_text(rotation=0))
)
chart.save(ROOT / "hongos_crecimiento.png", dpi=180, verbose=False)
print(f"Plantas relacionadas: {joined['ID'].nunique()}")
print("M6 se excluyó porque no tiene observaciones.")
print("Archivos creados: hongos_crecimiento.png y resumen_hongos.csv")
