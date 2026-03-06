. Voici le code : 

import os
import psycopg2
from neo4j import GraphDatabase

# Configuration (Inchangée ou à adapter selon ton environnement)
PG_HOST = os.getenv("PG_HOST", "localhost")
PG_PORT = int(os.getenv("PG_PORT", "5432"))
PG_DB   = os.getenv("PG_DB", "votre_base_postgres")
PG_USER = os.getenv("PG_USER", "postgres")
PG_PASS = os.getenv("PG_PASS", "")

NEO4J_URI  = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASS = os.getenv("NEO4J_PASS", "password")

BATCH = 5000

def fetch_batches(cur, query, batch=BATCH):
    cur.execute(query)
    while True:
        rows = cur.fetchmany(batch)
        if not rows: break
        yield rows

def main():
    pg = psycopg2.connect(host=PG_HOST, port=PG_PORT, dbname=PG_DB, user=PG_USER, password=PG_PASS)
    pg.autocommit = True
    neo = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))

    with pg.cursor() as cur, neo.session() as sess:
        print("Début de la migration...")

        # 1) Années
        for rows in fetch_batches(cur, "SELECT id_annee, annee FROM ANNEE;"):
            sess.run("""
                UNWIND $rows AS row
                MERGE (:Annee {id_annee: row.id_annee, valeur: row.annee})
            """, rows=[{"id_annee": r[0], "annee": r[1]} for r in rows])

        # 2) Départements
        for rows in fetch_batches(cur, "SELECT id_departements, code_departements, nom_departements FROM DEPARTEMENTS;"):
            sess.run("""
                UNWIND $rows AS row
                MERGE (:Departement {id_dept: row.id_dept, code: row.code, nom: row.nom})
            """, rows=[{"id_dept": r[0], "code": r[1], "nom": r[2]} for r in rows])

        # 3) Crime / Délit (Index)
        for rows in fetch_batches(cur, "SELECT code_index, libelle_index FROM CRIME_DELIT;"):
            sess.run("""
                UNWIND $rows AS row
                MERGE (:Crime {code_index: row.code, libelle: row.libelle})
            """, rows=[{"code": r[0], "libelle": r[1]} for r in rows])

        # 4) Services (avec jointure pour récupérer le libellé du type : Police/Gendarmerie)
        query_services = """
            SELECT s.id_service, s.type_service, s.libelle_service, t.libelle_type_service
            FROM SERVICE s
            LEFT JOIN TYPE_SERVICE t ON s.id_type_service = t.id_type_service;
        """
        for rows in fetch_batches(cur, query_services):
            sess.run("""
                UNWIND $rows AS row
                MERGE (s:Service {id_service: row.id_service})
                SET s.code_unite = row.type_service, 
                    s.nom = row.libelle_service,
                    s.corps = row.type_libelle
            """, rows=[{"id_service": r[0], "type_service": r[1], "libelle_service": r[2], "type_libelle": r[3]} for r in rows])

        # 5) Faits de Criminalité (Cœur du graphe)
        query_faits = """
            SELECT id_fait, id_annee, id_service, id_departement, code_index, nombre 
            FROM FAIT_CRIMINALITE;
        """
        for rows in fetch_batches(cur, query_faits):
            sess.run("""
                UNWIND $rows AS row
                MATCH (a:Annee {id_annee: row.id_annee})
                MATCH (s:Service {id_service: row.id_service})
                MATCH (d:Departement {id_dept: row.id_dept})
                MATCH (c:Crime {code_index: row.code_index})
                
                // Création du nœud Fait pour l'analyse multidimensionnelle
                MERGE (f:Fait {id_fait: row.id_fait})
                SET f.quantite = row.nombre
                
                // Création des relations
                MERGE (f)-[:SURVENU_EN]->(a)
                MERGE (f)-[:DECLARE_PAR]->(s)
                MERGE (f)-[:LOCALISE_DANS]->(d)
                MERGE (f)-[:TYPE_INFRACTION]->(c)
            """, rows=[{
                "id_fait": r[0], "id_annee": r[1], "id_service": r[2], 
                "id_dept": r[3], "code_index": r[4], "nombre": r[5]
            } for r in rows])

    neo.close()
    pg.close()
    print("Migration terminée avec succès !")

if __name__ == "__main__":
    main()




