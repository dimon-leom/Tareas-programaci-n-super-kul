from pathlib import Path

import pandas as pd
from plotnine import (
    aes, element_text, geom_line, geom_point, ggplot, labs,
    scale_color_manual, scale_x_discrete, theme, theme_minimal,
)

ROOT = Path(__file__).resolve().parent
treatments = pd.read_csv(ROOT / "01_Tratamientos.csv")
growth = pd.read_csv(ROOT / "03_Maiz_Growth.csv")

replicate_columns = [f"R{i}" for i in range(1, 7)]
treatment_map = treatments.loc[treatments["Planta"].eq("Maíz")].melt(
    id_vars=["Planta", "Frass MSN"], value_vars=replicate_columns,
    var_name="Replicate", value_name="Plant_ID",
).dropna(subset=["Plant_ID"])
treatment_map = treatment_map.rename(columns={"Plant_ID": "ID"})
treatment_map["Tratamiento"] = treatment_map["Frass MSN"].str.replace(
    r"^\d+\.", "", regex=True
).replace({"Seco": "Tratado a 65 °C"})

height_columns = [f"M{i}_height_cm" for i in range(1, 6)]
long_growth = growth.melt(
    id_vars=["ID"], value_vars=height_columns,
    var_name="Medición", value_name="Altura_cm",
).dropna(subset=["Altura_cm"])
long_growth["Medición"] = long_growth["Medición"].str.extract(r"(M\d+)")
long_growth["Altura_cm"] = pd.to_numeric(long_growth["Altura_cm"], errors="coerce")
long_growth = long_growth.dropna(subset=["Altura_cm"])
joined = long_growth.merge(treatment_map[["ID", "Tratamiento"]], on="ID", how="inner")

summary = joined.groupby(["Tratamiento", "Medición"], as_index=False).agg(
    Plantas_evaluadas=("Altura_cm", "count"),
    Altura_promedio_cm=("Altura_cm", "mean"),
    Desviacion_estandar_cm=("Altura_cm", "std"),
)
summary.to_csv(ROOT / "resumen_crecimiento_maiz.csv", index=False, encoding="utf-8-sig")

order = ["M1", "M2", "M3", "M4", "M5"]
summary["Medición"] = pd.Categorical(summary["Medición"], categories=order, ordered=True)
summary["Tratamiento"] = pd.Categorical(
    summary["Tratamiento"],
    categories=["Control", "Húmedo", "Tratado a 65 °C", "Autoclavado"],
    ordered=True,
)
chart = (
    ggplot(summary, aes(x="Medición", y="Altura_promedio_cm", color="Tratamiento", group="Tratamiento"))
    + geom_line(size=1.1)
    + geom_point(size=2.6)
    + scale_x_discrete(limits=order, labels={f"M{i}": f"Medición {i}" for i in range(1, 6)})
    + scale_color_manual(values={
        "Control": "#555555", "Húmedo": "#2A9D8F",
        "Tratado a 65 °C": "#E9A23B", "Autoclavado": "#6C63A8",
    })
    + labs(
        title="Crecimiento del maíz según tratamiento",
        subtitle="Altura promedio de las plantas por medición semanal",
        x="Medición", y="Altura promedio (cm)", color="Tratamiento del frass",
        caption="Promedios descriptivos agrupados entre concentraciones de frass y porcentajes de suelo donante.",
    )
    + theme_minimal(base_size=12)
    + theme(figure_size=(10, 6), legend_position="bottom",
            plot_title=element_text(weight="bold"), axis_text_x=element_text(rotation=0))
)
chart.save(ROOT / "crecimiento_maiz_tratamientos.png", dpi=180, verbose=False)
print(f"Plantas relacionadas: {joined['ID'].nunique()}")
print(f"Rango de alturas incluidas: M1-M5; mediciones totales: {len(joined)}")
print("Archivos creados: crecimiento_maiz_tratamientos.png, resumen_crecimiento_maiz.csv")
