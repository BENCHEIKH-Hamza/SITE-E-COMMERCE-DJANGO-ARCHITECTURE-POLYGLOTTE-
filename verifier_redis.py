"""
Script pour vérifier les paniers dans Redis
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'commerce.settings')
django.setup()

from shop.redis_service import RedisService
import redis

print("\n" + "="*60)
print("VERIFICATION DES PANIERS REDIS")
print("="*60 + "\n")

try:
    client = RedisService.get_client()
    
    # Test de connexion
    client.ping()
    print("[OK] Connexion Redis reussie\n")
    
    # Chercher toutes les clés de panier
    cart_keys = client.keys("cart:user:*")
    
    print(f"Nombre de paniers dans Redis: {len(cart_keys)}\n")
    
    if cart_keys:
        print("=== Paniers trouves ===\n")
        for key in cart_keys[:10]:  # Limiter à 10 paniers
            # Extraire l'ID utilisateur
            user_id = key.replace("cart:user:", "")
            
            # Récupérer le panier
            cart = RedisService.get_cart(user_id)
            
            # Compter les articles
            total_items = RedisService.get_cart_count(user_id)
            items_count = RedisService.get_cart_items_count(user_id)
            
            # TTL (Time To Live) - temps restant avant expiration
            ttl = client.ttl(key)
            ttl_days = ttl // (24 * 60 * 60) if ttl > 0 else 0
            
            print(f"Utilisateur ID: {user_id}")
            print(f"  Articles totaux: {total_items}")
            print(f"  Produits differents: {items_count}")
            if ttl > 0:
                print(f"  Expire dans: {ttl_days} jours ({ttl} secondes)")
            else:
                print(f"  Expiration: Pas d'expiration")
            
            if cart:
                print(f"  Details:")
                for product_id, quantity in list(cart.items())[:5]:  # Afficher max 5 produits
                    print(f"    - Produit {product_id}: {quantity} unite(s)")
                if len(cart) > 5:
                    print(f"    ... et {len(cart) - 5} autre(s) produit(s)")
            print()
    else:
        print("[INFO] Aucun panier trouve dans Redis")
        print("\nPour creer des paniers:")
        print("  1. Connectez-vous a votre site web")
        print("  2. Ajoutez des produits au panier")
        print("  3. Relancez ce script pour voir les paniers")
    
    # Statistiques générales
    print("="*60)
    print("STATISTIQUES")
    print("="*60)
    all_keys = client.keys("*")
    print(f"Total de cles dans Redis: {len(all_keys)}")
    
    # Compter les paniers
    cart_keys_count = len(client.keys("cart:user:*"))
    print(f"Nombre de paniers: {cart_keys_count}")
    
    # Informations sur Redis
    info = client.info('memory')
    print(f"\nMemoire utilisee: {info.get('used_memory_human', 'N/A')}")
    
except Exception as e:
    print(f"[ERREUR] {e}")
    print("\nVerifiez que:")
    print("  1. Redis est demarre")
    print("  2. Les parametres dans settings.py sont corrects")
    print("  3. Redis ecoute sur localhost:6379")

print("="*60 + "\n")


