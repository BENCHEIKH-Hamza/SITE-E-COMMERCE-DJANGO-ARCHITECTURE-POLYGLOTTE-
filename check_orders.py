"""
Script de test pour vérifier les commandes dans MongoDB
Usage: python check_orders.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'commerce.settings')
django.setup()

from shop.mongodb_service import MongoDBService

print("\n=== Vérification des commandes MongoDB ===\n")

# Vérifier la connexion
try:
    db = MongoDBService.get_database()
    print(f"[OK] Connexion à la base: {db.name}")
except Exception as e:
    print(f"[ERREUR] Connexion: {e}")
    exit(1)

# Obtenir la collection
collection = MongoDBService.get_orders_collection()
print(f"[OK] Collection: {collection.name}")

# Compter les documents
count = collection.count_documents({})
print(f"\nNombre de commandes dans MongoDB: {count}")

# Lister toutes les commandes
if count > 0:
    print("\n=== Commandes trouvées ===")
    orders = collection.find().sort('date_commande', -1)
    for i, order in enumerate(orders, 1):
        print(f"\n{i}. Commande ID: {order.get('_id')}")
        print(f"   Client: {order.get('client_name')} (ID: {order.get('client_id')})")
        print(f"   Montant: {order.get('montant_final')} DH")
        print(f"   État: {order.get('etat')}")
        print(f"   Date: {order.get('date_commande')}")
        print(f"   Items: {len(order.get('items', []))}")
else:
    print("\n[Aucune commande trouvée]")
    print("\nPour créer une commande de test:")
    print("  python manage.py test_mongodb")

print("\n=== Fin de la vérification ===\n")

