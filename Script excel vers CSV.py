import pandas as pd
import os

# 1. Configuration du chemin d'accès
file_path = r"C:\Users\Utilisateur\Documents\Cours 3eme année\SAE migration\crimes-et-delits-enregistres-par-les-services-de-gendarmerie-et-de-police-depuis-2012 (1).xlsx"
output_dir = r"C:\Users\Utilisateur\Documents\Cours 3eme année\SAE migration\CSV_Export"

# Créer le dossier de sortie s'il n'existe pas
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Charger toutes les feuilles du fichier Excel
xl = pd.ExcelFile(file_path)
all_sheets_data = []

print("Lecture des onglets en cours...")

for sheet_name in xl.sheet_names:
    # On détermine le type de service et l'année selon le nom de l'onglet
    type_srv = "Police" if "PN" in sheet_name else "Gendarmerie"
    # Extraction de l'année (les 4 derniers caractères du nom de l'onglet)
    try:
        annee_val = int(sheet_name[-4:])
    except:
        continue # Ignore les onglets sans année (ex: Sommaire)

    # Lecture de la feuille (on saute les premières lignes de titre si nécessaire)
    df = pd.read_excel(file_path, sheet_name=sheet_name, header=0)
    
    # Nettoyage rapide : on garde les colonnes utiles
    # (Adaptation selon la structure réelle de tes colonnes Excel)
    df['annee'] = annee_val
    df['type_service_libelle'] = type_srv
    all_sheets_data.append(df)

# Fusion de toutes les données
df_total = pd.concat(all_sheets_data, ignore_index=True)

# --- GÉNÉRATION DES FICHIERS DIMENSIONS ---

# 1. ANNEE
annee_df = pd.DataFrame({'id_annee': range(2012, 2022), 'annee': range(2012, 2022)})
annee_df.to_csv(os.path.join(output_dir, 'annee.csv'), index=False, sep=';')

# 2. TYPE_SERVICE
type_service_df = pd.DataFrame({
    'id_type_service': [1, 2],
    'libelle_type_service': ['Police', 'Gendarmerie']
})
type_service_df.to_csv(os.path.join(output_dir, 'type_service.csv'), index=False, sep=';')

# 3. DEPARTEMENTS (sans Région comme demandé)
deps = df_total[['code_departement', 'nom_departement']].drop_duplicates()
deps['id_departements'] = range(1, len(deps) + 1)
deps['id_region'] = None # Supprimé du modèle final
deps.to_csv(os.path.join(output_dir, 'departements.csv'), index=False, sep=';')

# 4. CRIME_DELIT
crimes = df_total[['code_index', 'libelle_index']].drop_duplicates()
crimes.to_csv(os.path.join(output_dir, 'crime_delit.csv'), index=False, sep=';')

# 5. SERVICE
services = df_total[['libelle_service', 'type_service_libelle']].drop_duplicates()
services['id_service'] = range(1, len(services) + 1)
services['code_service'] = services['type_service_libelle'].apply(lambda x: 'CSP' if x == 'Police' else 'CGD')
services.to_csv(os.path.join(output_dir, 'service.csv'), index=False, sep=';')

# --- GÉNÉRATION DE LA TABLE DE FAIT ---

# Jointures pour récupérer les IDs numériques
faits = df_total.merge(annee_df, on='annee')
faits = faits.merge(deps, on='code_departement')
faits = faits.merge(services, on='libelle_service')
faits = faits.merge(crimes, on='code_index')

fait_final = faits[['id_annee', 'id_service', 'id_departements', 'code_index', 'nombre']]
fait_final.insert(0, 'id_fait', range(1, len(fait_final) + 1))

fait_final.to_csv(os.path.join(output_dir, 'fait_criminalite.csv'), index=False, sep=';')

print(f"Succès ! Les fichiers CSV sont disponibles dans : {output_dir}")