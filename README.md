## Projet E‑Commerce NoSQL (Django + MongoDB + Neo4j + Redis)

Ce projet est une application d'e‑commerce moderne développée avec **Django** qui combine plusieurs technologies NoSQL pour illustrer un environnement multi‑bases de données :

- **SQLite**  pour les données de base (clients, produits, catégories, avis…)
- **MongoDB** pour stocker les **commandes** et leurs items dans un document unique
- **Neo4j** pour les **recommandations** de produits basées sur un graphe (clients ↔ produits)
- **Redis** pour gérer le **panier** des utilisateurs côté serveur (rapide et persistant)

L’application offre :
- Catalogue de produits (AirPods, iPhones, MacBooks, Apple Watch…)
- Authentification / inscription clients
- Panier d’achat optimisé via Redis
- Checkout qui enregistre les commandes dans MongoDB et les achats dans Neo4j
- Page « Mes commandes » (MongoDB)
- (Préparé) système de recommandations via Neo4j

---

## 1. Prérequis

### 1.1. Environnement général
- **OS** : Windows 
- **Python** : **3.11+** recommandé
- **Git** (optionnel, si vous clonez le dépôt)

### 1.2. Python / Django
- `Django>=5.2.0`
- `pymongo>=4.6.0`
- `neo4j>=5.15.0`
- `redis>=5.0.0`

Les dépendances sont listées dans `requirements.txt`.

### 1.3. Bases de données

#### SQLite
- Inclus par défaut avec Python et Django.
- Utilisé comme base SQL principale (fichier `db.sqlite3` à la racine du projet).

#### MongoDB
- Version recommandée : **MongoDB 6.x+**
- Écoute par défaut sur `mongodb://localhost:27017`
- Base utilisée : **`nosql_orders`**

Configuration dans `commerce/settings.py` :
```python
MONGODB_SETTINGS = {
    'host': 'localhost',
    'port': 27017,
    'db_name': 'nosql_orders',
}
```

#### Neo4j
- Version recommandée : **Neo4j 5.x+**
- Écoute par défaut sur `bolt://localhost:7687`
- Utilisez Neo4j Desktop ou Community Edition

Configuration actuelle (à adapter à votre mot de passe / database) dans `commerce/settings.py` :
```python
NEO4J_SETTINGS = {
    'uri': 'neo4j://localhost:7687',
    'user': 'neo4j',
    'password': 'root1234',  # À adapter à votre installation
    'database': 'e-commerce',  # ou 'neo4j' selon votre configuration
}
```

#### Redis
- Version recommandée : **Redis 6.x ou 7.x**
- Écoute par défaut sur `localhost:6379`

Configuration dans `commerce/settings.py` :
```python
REDIS_SETTINGS = {
    'host': 'localhost',
    'port': 6379,
    'db': 0,
    'decode_responses': True,
}
```

---

## 2. Installation

### 2.1. Cloner le projet (ou copier les fichiers)

```bash
cd C:\Users\user\Desktop
git clone <url-du-depot> nosql
cd nosql\NOSQL
```

Si vous n’utilisez pas Git, placez simplement tout le contenu dans `C:\Users\user\Desktop\nosql\NOSQL`.

### 2.2. Créer et activer un environnement virtuel (fortement recommandé)

```bash
python -m venv .venv
.\.venv\Scripts\activate  # Windows
# ou
source .venv/bin/activate  # Linux / macOS
```

### 2.3. Installer les dépendances Python

Depuis le dossier `NOSQL` :

```bash
pip install -r requirements.txt
```

### 2.4. Configurer les services externes

#### MongoDB
1. Installer MongoDB Community (ou utiliser Docker)
2. Démarrer le service MongoDB (sur `localhost:27017`)
3. Lancer la commande de test :
   ```bash
   python manage.py test_mongodb
   ```
   Elle vérifie la connexion et la base `nosql_orders`.

#### Neo4j
1. Installer Neo4j Desktop / Community
2. Créer une base (ex. `e-commerce`) et définir un mot de passe
3. Mettre à jour `NEO4J_SETTINGS` dans `commerce/settings.py` (user, password, database)
4. Démarrer Neo4j
5. Tester :
   ```bash
   python manage.py test_neo4j
   ```

#### Redis
1. Installer Redis (ou Memurai sous Windows)
2. Démarrer Redis (port 6379)
3. Tester :
   ```bash
   python manage.py test_redis
   ```

### 2.5. Préparer la base de données SQLite

Appliquer les migrations Django :

```bash
python manage.py migrate
```

Créer un superutilisateur (accès admin) :

```bash
python manage.py createsuperuser
```

### 2.6. Importer les produits et images

Une commande est fournie pour importer les images du dossier `shop/templates/shop/image` comme produits avec des catégories logiques (**AirPods**, **Phone**, **Computer**) :

```bash
python manage.py import_products_categories
```

Cette commande :
- Crée les catégories `AirPods`, `Phone`, `Computer`
- Crée les marques `Apple`, `Samsung`, `Générique`
- Associe chaque image (AirPods, iPhones, MacBooks, Apple Watch, etc.) à un produit avec un nom logique et un prix par défaut

---

## 3. Commandes de lancement et de test

### 3.1. Lancer le serveur de développement Django

Depuis le dossier `NOSQL` :

```bash
python manage.py runserver
```

Puis ouvrir le navigateur sur :
- `http://127.0.0.1:8000/` → boutique (home)
- `http://127.0.0.1:8000/admin/` → interface d’administration Django

### 3.2. Tests individuels des services

#### MongoDB (commandes)

```bash
python manage.py test_mongodb
```

Ce test :
- Vérifie la connectivité MongoDB
- Crée une commande de test dans la collection `commandes` de `nosql_orders`
- Supprime ensuite la commande de test

#### Neo4j (recommandations)

```bash
python manage.py test_neo4j
```

Ce test :
- Vérifie la connexion Neo4j
- Crée un client et quelques produits dans le graphe
- Enregistre des achats de test (relations `A_ACHETE`)
- Génère quelques recommandations et produits similaires

Vous pouvez ensuite visualiser les données dans Neo4j Browser :
- `http://localhost:7474`

#### Redis (panier)

```bash
python manage.py test_redis
```

Ce test :
- Vérifie la connexion Redis
- Crée un panier de test pour un utilisateur fictif (ID 999)
- Ajoute / met à jour / supprime des produits du panier
- Vide le panier en fin de test

Vous pouvez également inspecter les paniers via :

```bash
python verifier_redis.py
```

qui affiche toutes les clés de type `cart:user:{id}` et leurs contenus.

#### Vérification Neo4j détaillée

```bash
python verifier_neo4j.py
```

Affiche :
- Nombre de nœuds `Client`, `Produit`
- Nombre de relations `A_ACHETE`, `A_VU`
- Derniers achats enregistrés

#### Vérification MongoDB détaillée

```bash
python check_orders.py
python verifier_commande.py
```

Permettent de lister les commandes présentes dans MongoDB.

#### Test des recommandations Neo4j

```bash
python test_recommendations.py
```

Génère et affiche des recommandations pour un client donné (ID configuré dans le script).

---

## 4. Flux fonctionnel (résumé)

1. **Catalogue** : les produits sont stockés en SQL (`Produit`, `Categorie`, `Marque`)
2. **Panier** :
   - Utilisateur connecté → panier dans **Redis** (`cart:user:{id}`)
   - Utilisateur non connecté → panier en **session Django**
3. **Commande** :
   - Lors du checkout, la commande et ses items sont enregistrés dans **MongoDB** (`commandes`)
   - Le panier Redis est vidé
4. **Recommandations** :
   - Lors d’un achat, les relations Client–Produit sont créées dans **Neo4j**
   - Neo4j est utilisé pour calculer des produits recommandés ou similaires (scripts de test fournis)

---

## 5. Pistes d’amélioration

- Ajouter une véritable page « Produits recommandés » pour le client (en utilisant `Neo4jService.get_recommendations`)
- Ajouter des tests unitaires automatisés
- Utiliser Docker : orchestrer MongoDB, Neo4j, Redis et Django via `docker-compose`
- Ajouter une authentification plus avancée (JWT, OAuth)
- Internationalisation (i18n) des textes et des prix

---

## 6. Support

Si vous rencontrez des erreurs :
1. Vérifiez que **MongoDB**, **Neo4j** et **Redis** sont bien démarrés
2. Vérifiez les paramètres dans `commerce/settings.py`
3. Utilisez les commandes de test (`test_mongodb`, `test_neo4j`, `test_redis`) pour diagnostiquer
4. Consultez la console Django pour les erreurs détaillées

Ce README peut bien sûr être adapté / complété en fonction de vos besoins (déploiement, Docker, CI/CD, etc.).


