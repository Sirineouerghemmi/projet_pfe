import pandas as pd

# lire le fichier excel
df = pd.read_excel("data/input/facture.xlsx")

# supprimer lignes totalement vides
df = df.dropna(how="all")

# sauvegarder en json
df.to_json(
    "data/output/output_excel.json",
    orient="records",
    indent=2,
    force_ascii=False
)

print("✅ Extraction terminée : output_excel.json créé")