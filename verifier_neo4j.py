"""
Script pour vérifier que Neo4j fonctionne correctement
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'commerce.settings')
django.setup()

from shop.neo4j_service import Neo4jService

print("\n" + "="*60)
print("VERIFICATION NEO4J")
print("="*60 + "\n")

try:
    driver = Neo4jService.get_driver()
    
    with driver.session(database="e-commerce") as session:
        # Compter les clients
        result = session.run("MATCH (c:Client) RETURN count(c) as count")
        client_count = result.single()['count']
        print(f"Clients dans Neo4j: {client_count}")
        
        # Compter les produits
        result = session.run("MATCH (p:Produit) RETURN count(p) as count")
        product_count = result.single()['count']
        print(f"Produits dans Neo4j: {product_count}")
        
        # Compter les achats
        result = session.run("MATCH ()-[r:A_ACHETE]->() RETURN count(r) as count")
        purchase_count = result.single()['count']
        print(f"Achats enregistres: {purchase_count}")
        
        # Compter les vues
        result = session.run("MATCH ()-[r:A_VU]->() RETURN count(r) as count")
        view_count = result.single()['count']
        print(f"Vues enregistrees: {view_count}")
        
        # Derniers achats
        result = session.run("""
            MATCH (c:Client)-[r:A_ACHETE]->(p:Produit)
            RETURN c.id as client_id, c.name as client_name, 
                   p.id as product_id, p.name as product_name,
                   r.purchase_count as count
            ORDER BY r.last_purchase DESC
            LIMIT 5
        """)
        
        purchases = list(result)
        if purchases:
            print("\nDerniers achats:")
            for record in purchases:
                print(f"  - {record['client_name']} (ID: {record['client_id']})")
                print(f"    -> {record['product_name']} (ID: {record['product_id']})")
                print(f"    Achete {record['count']} fois")
                print()
        else:
            print("\n[Aucun achat trouve]")
            print("  Passez une commande sur votre site pour creer des donnees")
    
    print("[OK] Neo4j fonctionne correctement!")
    
except Exception as e:
    print(f"[ERREUR] {e}")
    print("\nVerifiez que:")
    print("  1. Neo4j est demarre")
    print("  2. Les parametres dans settings.py sont corrects")
    print("  3. Le mot de passe Neo4j est correct")

print("="*60 + "\n")

