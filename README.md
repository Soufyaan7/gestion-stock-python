# Application de Gestion de Stock (Logistique) 📦

Application de gestion de stock développée en **Python** pour optimiser les flux logistiques.
Conçue initialement pour un environnement de grande distribution (Atacadao), cette solution permet de suivre les stocks en temps réel, gérer les produits et sécuriser les accès.

## 🚀 Fonctionnalités Clés

* **Authentification Sécurisée** : Hashage des mots de passe (SHA-256) et gestion des rôles (Admin/Employé).
* **Gestion CRUD** : Création, Lecture, Mise à jour et Suppression des produits.
* **Système d'Alerte** : Détection automatique des ruptures de stock et seuils critiques.
* **Audit & Logs** : Traçabilité complète des actions utilisateurs (Qui a fait Quoi et Quand).
* **Performance** : Base de données SQLite locale optimisée avec requêtes paramétrées (protection Injection SQL).

    ## 🛠️ Stack Technique

* **Langage :** Python 3.x
* **Base de données :** SQLite3 (intégrée via module `sqlite3`)
* **Sécurité :** `hashlib`, `getpass`
* **Gestion de fichiers :** `os`, `csv`

## 📥 Installation et Utilisation

1.  **Cloner le projet :**
    ```bash
    git clone [https://github.com/ton-pseudo/gestion-stock-python.git](https://github.com/ton-pseudo/gestion-stock-python.git)
    cd gestion-stock-python
    ```

2.  **Lancer l'application :**
    ```bash
    python main.py
    ```

3.  **Identifiants par défaut :**
    * Utilisateur : `admin`
    * Mot de passe : `admin123`

## 🔮 Roadmap (Prochaines Évolutions Web)

Ce projet est une base solide actuellement en CLI (Command Line Interface). Mon objectif est de le faire évoluer vers une architecture **Full-Stack Web** moderne :

* [ ] **Backend API** : Migration de la logique métier vers une API REST (Flask ou Django).
* [ ] **Frontend** : Développement d'un tableau de bord interactif avec **React.js**.
* [ ] **Base de Données** : Passage à PostgreSQL pour supporter la charge multi-utilisateurs.
* [ ] **Dockerisation** : Conteneurisation de l'application pour faciliter le déploiement.

## 👤 Auteur

**Soufiane CHIB**
*Étudiant en Génie Informatique | Futur Développeur Full-Stack*