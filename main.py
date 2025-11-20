#!/usr/bin/env python3
# main.py - Gestion de stock (un seul fichier)
import sqlite3
from datetime import datetime
import hashlib
import os
import sys
import csv

"""
Application de Gestion de Stock - Atacadao Logistics
----------------------------------------------------
Auteur  : Soufiane CHIB
Date    : 2025
Description :
    Application CLI pour la gestion des stocks, incluant l'authentification,
    la journalisation des actions (logs), les alertes de stock faible
    et l'exportation de données.
"""

DB_FILE = "stock.db"

# ---------- Helpers ----------
def hash_password(password: str) -> str:
    """Retourne le haché sha256 d'un mot de passe (hex)."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ---------- Connexion DB ----------
conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()

# ---------- Création / Migration des tables ----------
def Creation_base_de_donnes():
    cur.execute('''
    CREATE TABLE IF NOT EXISTS utilisateurs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom_utilisateur TEXT UNIQUE NOT NULL,
        mot_de_passe TEXT NOT NULL
    )
    ''')
    conn.commit()

    cur.execute("PRAGMA table_info(utilisateurs)")
    cols = [r[1] for r in cur.fetchall()]
    if "role" not in cols:
        try:
            cur.execute("ALTER TABLE utilisateurs ADD COLUMN role TEXT NOT NULL DEFAULT 'employe'")
            conn.commit()
            print("[DB] Colonne 'role' ajoutée à la table 'utilisateurs'.")
        except sqlite3.OperationalError as e:
            print("[DB] Impossible d'ajouter la colonne 'role' :", e)

    cur.execute('''
    CREATE TABLE IF NOT EXISTS produits (
        code INTEGER PRIMARY KEY,
        nom TEXT NOT NULL,
        quantite INTEGER NOT NULL,
        prix REAL NOT NULL,
        seuil INTEGER NOT NULL,
        date_ajout TEXT,
        date_modification TEXT
    )
    ''')
    conn.commit()

    cur.execute('''
    CREATE TABLE IF NOT EXISTS journal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        utilisateur TEXT NOT NULL,
        action TEXT NOT NULL,
        date_action TEXT NOT NULL
    )
    ''')
    conn.commit()

Creation_base_de_donnes()

# ---------- Admin par défaut ----------
def creer_admin_defaut():
    cur.execute("SELECT * FROM utilisateurs WHERE nom_utilisateur = ?", ("admin",))
    if not cur.fetchone():
        pw_hache = hash_password("admin123")
        cur.execute("INSERT INTO utilisateurs (nom_utilisateur, mot_de_passe, role) VALUES (?, ?, ?)",
                    ("admin", pw_hache, "admin"))
        conn.commit()
        print("Compte administrateur par défaut créé : admin / admin123")

creer_admin_defaut()

# ---------- Journal ----------
def enregistrer_action(utilisateur: str, action: str):
    date = now_str()
    cur.execute("INSERT INTO journal (utilisateur, action, date_action) VALUES (?, ?, ?)",
                (utilisateur, action, date))
    conn.commit()

def afficher_journal():
    cur.execute("SELECT utilisateur, action, date_action FROM journal ORDER BY date_action DESC")
    rows = cur.fetchall()
    if not rows:
        print("\nAucun enregistrement dans le journal.")
        return
    print("\nJournal des activités (récent d'abord) :")
    print("-" * 60)
    for u, a, d in rows:
        print(f"{d} | {u} | {a}")
    print("-" * 60)

# ---------- Alertes ----------
def alerte_stock_faible():
    cur.execute("SELECT code, nom, quantite, seuil FROM produits WHERE quantite < seuil")
    produits = cur.fetchall()
    if produits:
        print("\nAlerte stock faible / rupture :")
        for code, nom, quantite, seuil in produits:
            manque = max(seuil - quantite, 0)
            status = "RUPTURE" if quantite <= 0 else f"manque {manque}"
            print(f"- {nom} (Code {code}) : quantité={quantite}, seuil={seuil} → {status}")
    else:
        print("\nAucun produit en rupture ou stock faible.")

def alerte_modifications_recente(limit=5):
    cur.execute("""
        SELECT code, nom, date_modification
        FROM produits
        WHERE date_modification IS NOT NULL
        ORDER BY date_modification DESC
        LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    if rows:
        print("\nProduits modifiés récemment :")
        for code, nom, date_modif in rows:
            print(f"- {nom} (Code {code}) → modifié le {date_modif}")
    else:
        print("\nAucune modification récente.")

# ---------- Utilisateurs ----------
def ajouter_utilisateur(nom_admin):
    nom = input("Nom d'utilisateur à ajouter: ").strip()
    if not nom:
        print("Nom invalide.")
        return
    mot_de_passe = input("Mot de passe: ").strip()
    if not mot_de_passe or len(mot_de_passe) < 6:
        print("Mot de passe invalide (min 6 caractères).")
        return
    role = input("Rôle (admin/employe) [employe par défaut]: ").strip().lower() or "employe"
    if role not in ("admin", "employe"):
        print("Rôle invalide.")
        return
    mot_de_passe_hache = hash_password(mot_de_passe)
    try:
        cur.execute("INSERT INTO utilisateurs (nom_utilisateur, mot_de_passe, role) VALUES (?, ?, ?)",
                    (nom, mot_de_passe_hache, role))
        conn.commit()
        print("Utilisateur ajouté.")
        enregistrer_action(nom_admin, f"Ajout utilisateur {nom} (role={role})")
    except sqlite3.IntegrityError:
        print("Nom d'utilisateur déjà existant.")

def lister_utilisateurs():
    cur.execute("SELECT id, nom_utilisateur, role FROM utilisateurs")
    rows = cur.fetchall()
    print("\nListe des utilisateurs :")
    print("-" * 40)
    for idu, nom, role in rows:
        print(f"{idu} | {nom} | {role}")
    print("-" * 40)

def supprimer_utilisateur(admin_nom):
    lister_utilisateurs()
    cible = input("Nom d'utilisateur à supprimer: ").strip()
    if not cible:
        print("Nom invalide.")
        return
    if cible == "admin":
        print("Impossible de supprimer l'utilisateur par défaut 'admin'.")
        return
    cur.execute("SELECT * FROM utilisateurs WHERE nom_utilisateur = ?", (cible,))
    if not cur.fetchone():
        print("Utilisateur non trouvé.")
        return
    confirm = input(f"Confirmer suppression de '{cible}' ? (o/n) : ").strip().lower()
    if confirm == 'o':
        cur.execute("DELETE FROM utilisateurs WHERE nom_utilisateur = ?", (cible,))
        conn.commit()
        print("Utilisateur supprimé.")
        enregistrer_action(admin_nom, f"Suppression utilisateur {cible}")
    else:
        print("Opération annulée.")

# ---------- Produits ----------
def ajouter_produit(utilisateur_connecte):
    try:
        code = int(input("Code produit (entier) : ").strip())
    except ValueError:
        print("Code invalide.")
        return
    nom = input("Nom produit: ").strip()
    if not nom:
        print("Nom invalide.")
        return
    try:
        quantite = int(input("Quantité: ").strip())
        prix = float(input("Prix (ex: 12.50): ").strip())
        seuil = int(input("Seuil d'alerte: ").strip())
    except ValueError:
        print("Valeurs numériques invalides.")
        return

    if quantite < 0 or prix <= 0 or seuil < 0:
        print("Les valeurs doivent être positives (prix > 0, quantité ≥ 0, seuil ≥ 0).")
        return

    date_ajout = now_str()
    try:
        cur.execute("""
            INSERT INTO produits (code, nom, quantite, prix, seuil, date_ajout, date_modification)
            VALUES (?, ?, ?, ?, ?, ?, NULL)
        """, (code, nom, quantite, prix, seuil, date_ajout))
        conn.commit()
        print("Produit ajouté avec succès.")
        enregistrer_action(utilisateur_connecte, f"Ajout produit {nom} (Code {code})")
        alerte_stock_faible()
    except sqlite3.IntegrityError:
        print("Erreur : code déjà existant.")

def modifier_produit(utilisateur_connecte):
    try:
        code = int(input("Code du produit à modifier: ").strip())
    except ValueError:
        print("Code invalide.")
        return
    cur.execute("SELECT code, nom, quantite, prix, seuil FROM produits WHERE code = ?", (code,))
    p = cur.fetchone()
    if not p:
        print("Produit introuvable.")
        return
    _, nom_old, quant_old, prix_old, seuil_old = p
    print(f"Produit trouvé : {nom_old} | q={quant_old} | prix={prix_old} | seuil={seuil_old}")
    nouveau_nom = input("Nouveau nom (laisser vide pour garder) : ").strip() or nom_old
    try:
        v = input("Nouvelle quantité (laisser vide pour garder) : ").strip()
        nouvelle_quantite = int(v) if v != "" else quant_old

        v = input("Nouveau prix (laisser vide pour garder) : ").strip()
        nouveau_prix = float(v) if v != "" else prix_old

        v = input("Nouveau seuil (laisser vide pour garder) : ").strip()
        nouveau_seuil = int(v) if v != "" else seuil_old
    except ValueError:
        print("Valeurs numériques invalides.")
        return

    if nouvelle_quantite < 0 or nouveau_prix <= 0 or nouveau_seuil < 0:
        print("Les valeurs doivent être positives.")
        return

    date_modif = now_str()
    cur.execute("""
        UPDATE produits SET nom = ?, quantite = ?, prix = ?, seuil = ?, date_modification = ? WHERE code = ?
    """, (nouveau_nom, nouvelle_quantite, nouveau_prix, nouveau_seuil, date_modif, code))
    conn.commit()
    print("Produit modifié.")
    enregistrer_action(utilisateur_connecte, f"Modification produit {nouveau_nom} (Code {code})")
    alerte_stock_faible()
    alerte_modifications_recente()

def afficher_produits():
    cur.execute("SELECT code, nom, quantite, prix, seuil, date_ajout, date_modification FROM produits ORDER BY nom")
    rows = cur.fetchall()
    if not rows:
        print("\nAucun produit trouvé.")
        return
    print("\nListe des produits :")
    print("-" * 110)
    print(f"{'Code':<6} | {'Nom':<20} | {'Quantité':<8} | {'Prix(MAD)':<10} | {'Seuil':<6} | {'Date ajout':<20} | {'Date modif':<20}")
    print("-" * 110)
    for code, nom, q, prix, seuil, da, dm in rows:
        print(f"{code:<6} | {nom:<20} | {q:<8} | {prix:<10.2f} | {seuil:<6} | {da or '-':<20} | {dm or '-':<20}")
    print("-" * 110)

def produits_en_alerte():
    cur.execute("SELECT code, nom, quantite, seuil FROM produits WHERE quantite < seuil ORDER BY nom")
    rows = cur.fetchall()
    if not rows:
        print("\nAucun produit en rupture ou stock faible.")
        return
    print("\nProduits en alerte :")
    for code, nom, q, seuil in rows:
        manque = max(seuil - q, 0)
        status = "RUPTURE" if q <= 0 else f"manque {manque}"
        print(f"- {nom} (code {code}) : q={q}, seuil={seuil} → {status}")

def recherche_produit():
    try:
        code = int(input("Saisir le code du produit à chercher: ").strip())
    except ValueError:
        print("Code invalide.")
        return
    cur.execute("SELECT code, nom, quantite, prix, seuil FROM produits WHERE code = ?", (code,))
    r = cur.fetchone()
    if r:
        code, nom, q, prix, seuil = r
        print(f"\nProduit trouvé :\nCode: {code}\nNom: {nom}\nQuantité: {q}\nPrix: {prix} MAD\nSeuil: {seuil}")
    else:
        print("Produit introuvable.")

def supprimer_produit(utilisateur_connecte):
    try:
        code = int(input("Saisir le code du produit à supprimer: ").strip())
    except ValueError:
        print("Code invalide.")
        return
    cur.execute("SELECT nom FROM produits WHERE code = ?", (code,))
    r = cur.fetchone()
    if not r:
        print("Produit non trouvé.")
        return
    nom = r[0]
    confirm = input(f"Confirmer suppression de '{nom}' (code {code}) ? (o/n) : ").strip().lower()
    if confirm == 'o':
        cur.execute("DELETE FROM produits WHERE code = ?", (code,))
        conn.commit()
        print("Produit supprimé.")
        enregistrer_action(utilisateur_connecte, f"Suppression produit {nom} (Code {code})")
        alerte_stock_faible()
    else:
        print("Opération annulée.")

# ---------- Export / Import CSV ----------
def export_csv():
    cur.execute("SELECT code, nom, quantite, prix, seuil, date_ajout, date_modification FROM produits")
    rows = cur.fetchall()
    if not rows:
        print("Aucun produit à exporter.")
        return
    with open("produits.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Code", "Nom", "Quantité", "Prix", "Seuil", "Date ajout", "Date modif"])
        writer.writerows(rows)
    print("Produits exportés dans produits.csv")

def import_csv(utilisateur_connecte):
    if not os.path.exists("produits.csv"):
        print("Le fichier produits.csv est introuvable.")
        return
    with open("produits.csv", "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                cur.execute("""
                    INSERT OR REPLACE INTO produits (code, nom, quantite, prix, seuil, date_ajout, date_modification)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    int(row["Code"]),
                    row["Nom"],
                    int(row["Quantité"]),
                    float(row["Prix"]),
                    int(row["Seuil"]),
                    row["Date ajout"] or now_str(),
                    row["Date modif"]
                ))
            except Exception as e:
                print(f"Erreur import ligne {row}: {e}")
    conn.commit()
    print("Import terminé depuis produits.csv")
    enregistrer_action(utilisateur_connecte, "Import CSV produits")

# ---------- Tri et stats ----------
def tri_produit():
    critere = input("Trier par (nom / prix / quantite): ").strip().lower()
    if critere not in ("nom", "prix", "quantite"):
        print("Critère invalide.")
        return
    cur.execute(f"SELECT code, nom, quantite, prix, seuil FROM produits ORDER BY {critere} ASC")
    rows = cur.fetchall()
    if not rows:
        print("Aucun produit.")
        return
    print(f"\nProduits triés par {critere} :")
    print("-" * 80)
    print(f"{'Code':<6} | {'Nom':<20} | {'Quantité':<8} | {'Prix(MAD)':<10} | {'Seuil':<6}")
    print("-" * 80)
    for code, nom, q, prix, seuil in rows:
        print(f"{code:<6} | {nom:<20} | {q:<8} | {prix:<10.2f} | {seuil:<6}")
    print("-" * 80)

def affiche_stats():
    cur.execute("SELECT COUNT(*) FROM produits")
    nombre_prod = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM produits WHERE quantite = 0")
    prod_fini = cur.fetchone()[0] or 0
    cur.execute("SELECT SUM(quantite * prix) FROM produits")
    prod_val = cur.fetchone()[0] or 0.0
    cur.execute("SELECT COUNT(*) FROM produits WHERE quantite < 20 AND quantite > 0")
    prod_presque = cur.fetchone()[0] or 0
    cur.execute("SELECT nom, prix FROM produits ORDER BY prix DESC LIMIT 1")
    top = cur.fetchone()
    prod_cher = f"{top[0]} ({top[1]} MAD)" if top else "N/A"
    print("\n--- Statistiques ---")
    print(f"Nombre total de produits: {nombre_prod}")
    print(f"Produits en rupture (q=0): {prod_fini}")
    print(f"Produits presque finis (0<q<20): {prod_presque}")
    print(f"Valeur totale approximative du stock: {prod_val} MAD")
    print(f"Produit le plus cher: {prod_cher}")

# ---------- Authentification ----------
def login():
    print("\n=== Connexion ===")
    nom = input("Nom d'utilisateur: ").strip()
    mot_de_passe = input("Mot de passe: ").strip()
    if not nom or not mot_de_passe:
        print("Nom ou mot de passe vide.")
        return None

    mot_hache = hash_password(mot_de_passe)
    cur.execute("SELECT nom_utilisateur, role, mot_de_passe FROM utilisateurs WHERE nom_utilisateur = ?", (nom,))
    row = cur.fetchone()
    if not row:
        print("Nom d'utilisateur ou mot de passe incorrect.")
        return None
    nom_db, role_db, mot_db = row[0], row[1], row[2]

    if mot_db == mot_hache:
        print(f"Bienvenue {nom_db} ! Rôle: {role_db}")
        return (nom_db, role_db)
    if mot_db == mot_de_passe:
        new_hash = mot_hache
        cur.execute("UPDATE utilisateurs SET mot_de_passe = ? WHERE nom_utilisateur = ?", (new_hash, nom_db))
        conn.commit()
        print("Mot de passe migré en haché pour la sécurité.")
        print(f"Bienvenue {nom_db} ! Rôle: {role_db}")
        return (nom_db, role_db)
    print("Nom d'utilisateur ou mot de passe incorrect.")
    return None

# ---------- Menus ----------
def menu_admin(nom_util):
    while True:
        print("\n--- MENU ADMIN ---")
        print("1. Ajouter un produit")
        print("2. Modifier un produit")
        print("3. Afficher tous les produits")
        print("4. Voir produits en rupture / alerte")
        print("5. Rechercher un produit")
        print("6. Supprimer un produit")
        print("7. Trier produits (par nom/prix/quantite)")
        print("8. Statistiques")
        print("9. Ajouter un utilisateur")
        print("10. Lister utilisateurs")
        print("11. Supprimer un utilisateur")
        print("12. Afficher journal d'activités")
        print("13. Exporter produits en CSV")
        print("14. Importer produits depuis CSV")
        print("0. Quitter")
        choix = input("Choix: ").strip()
        if choix == '1':
            ajouter_produit(nom_util)
        elif choix == '2':
            modifier_produit(nom_util)
        elif choix == '3':
            afficher_produits()
        elif choix == '4':
            produits_en_alerte()
        elif choix == '5':
            recherche_produit()
        elif choix == '6':
            supprimer_produit(nom_util)
        elif choix == '7':
            tri_produit()
        elif choix == '8':
            affiche_stats()
        elif choix == '9':
            ajouter_utilisateur(nom_util)
        elif choix == '10':
            lister_utilisateurs()
        elif choix == '11':
            supprimer_utilisateur(nom_util)
        elif choix == '12':
            afficher_journal()
        elif choix == '13':
            export_csv()
        elif choix == '14':
            import_csv(nom_util)
        elif choix == '0':
            print("Déconnexion.")
            break
        else:
            print("Choix invalide.")

def menu_employe(nom_util):
    while True:
        print("\n--- MENU EMPLOYÉ ---")
        print("1. Afficher tous les produits")
        print("2. Voir produits en rupture / alerte")
        print("3. Rechercher un produit")
        print("4. Modifier un produit")
        print("0. Quitter")
        choix = input("Choix: ").strip()
        if choix == '1':
            afficher_produits()
        elif choix == '2':
            produits_en_alerte()
        elif choix == '3':
            recherche_produit()
        elif choix == '4':
            modifier_produit(nom_util)
        elif choix == '0':
            print("Déconnexion.")
            break
        else:
            print("Choix invalide.")

# ---------- Démarrage ----------
def main():
    print("=== Système de gestion de stock - ATACADAO TAZA ===")
    # Alertes globales au démarrage (après création/migration)
    alerte_stock_faible()
    alerte_modifications_recente()

    auth = login()
    if not auth:
        print("Accès refusé.")
        return
    nom_util, role = auth[0], auth[1]
    if role == "admin":
        menu_admin(nom_util)
    else:
        menu_employe(nom_util)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterruption par l'utilisateur.")
    finally:
        conn.close()
        print("Connexion DB fermée. Au revoir.")
