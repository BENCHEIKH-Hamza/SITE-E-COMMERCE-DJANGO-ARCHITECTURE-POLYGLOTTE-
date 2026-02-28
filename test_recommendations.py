"""
Script pour tester les recommandations Neo4j
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'commerce.settings')
django.setup()

from shop.neo4j_service import Neo4jService

print("\n" + "="*60)
print("TEST DES RECOMMANDATIONS NEO4J")
print("="*60 + "\n")

# Obtenir des recommandations pour un client
client_id = 1  # Changez cet ID selon vos données

print(f"Generation de recommandations pour le client ID: {client_id}\n")

try:
    recommendations = Neo4jService.get_recommendations(client_id, limit=10)
    
    if recommendations:
        print(f"[OK] {len(recommendations)} recommandations generees:\n")
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. Produit ID: {rec['product_id']}")
            print(f"   Score: {rec['score']}")
            print(f"   Source: {rec['source']}")
            print()
    else:
        print("[INFO] Aucune recommandation trouvee")
        print("\nC'est normal si:")
        print("  - Le client n'a pas encore d'historique d'achat")
        print("  - Aucun autre client n'a achete les memes produits")
        print("\nPour avoir des recommandations:")
        print("  1. Passez des commandes avec plusieurs clients")
        print("  2. Faites acheter des produits similaires a differents clients")
        
except Exception as e:
    print(f"[ERREUR] {e}")

print("="*60 + "\n")

