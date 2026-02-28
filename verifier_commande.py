"""
Script pour vérifier où sont stockées les commandes
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'commerce.settings')
django.setup()

from shop.models import Commande, ItemCommande
from shop.mongodb_service import MongoDBService

print("\n" + "="*60)
print("VERIFICATION DES COMMANDES")
print("="*60 + "\n")

# 1. Vérifier SQLite
print("1. COMMANDES DANS SQLITE (Django ORM):")
sqlite_count = Commande.objects.count()
print(f"   Nombre de commandes: {sqlite_count}")

if sqlite_count > 0:
    print("   [ATTENTION] Des commandes sont encore dans SQLite!")
    for cmd in Commande.objects.all()[:3]:
        print(f"   - Commande #{cmd.id}: {cmd.montant_final} DH")
else:
    print("   [OK] Aucune commande dans SQLite (normal)")

print()

# 2. Vérifier MongoDB
print("2. COMMANDES DANS MONGODB:")
mongo_count = 0
try:
    collection = MongoDBService.get_orders_collection()
    mongo_count = collection.count_documents({})
    print(f"   Nombre de commandes: {mongo_count}")
    
    if mongo_count > 0:
        print("   [OK] Commandes trouvees dans MongoDB!")
        print("\n   Details des commandes:")
        orders = collection.find().sort('date_commande', -1).limit(5)
        for i, order in enumerate(orders, 1):
            print(f"\n   {i}. Commande MongoDB ID: {order.get('_id')}")
            print(f"      Client: {order.get('client_name')} (SQL ID: {order.get('client_id')})")
            print(f"      Montant: {order.get('montant_final')} DH")
            print(f"      Etat: {order.get('etat')}")
            print(f"      Date: {order.get('date_commande')}")
            print(f"      Items: {len(order.get('items', []))}")
    else:
        print("   [ATTENTION] Aucune commande dans MongoDB")
        
except Exception as e:
    print(f"   [ERREUR] Erreur lors de l'acces a MongoDB: {e}")
    mongo_count = -1

print("\n" + "="*60)
print("CONCLUSION:")
print("="*60)
if sqlite_count == 0 and mongo_count > 0:
    print("[OK] Tout est correct: Les commandes sont bien dans MongoDB!")
    print("  Si vous ne les voyez pas dans MongoDB Compass:")
    print("  1. Cliquez sur l'onglet 'Documents' (pas 'Aggregations')")
    print("  2. Cliquez sur le bouton Refresh")
    print("  3. Verifiez que vous etes dans la base 'nosql_orders'")
elif sqlite_count > 0:
    print("[PROBLEME] Des commandes sont encore dans SQLite!")
    print("  Verifiez le code de checkout_view()")
else:
    print("[INFO] Aucune commande trouvee (normal si vous n'avez pas encore cree de commande)")
print("="*60 + "\n")

