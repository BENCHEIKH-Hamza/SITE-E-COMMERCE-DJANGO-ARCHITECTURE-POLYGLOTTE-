"""
Commande Django pour tester la connexion Neo4j
Usage: python manage.py test_neo4j
"""
from django.core.management.base import BaseCommand
from shop.neo4j_service import Neo4jService


class Command(BaseCommand):
    help = 'Teste la connexion Neo4j et les operations de recommandation'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n=== Test de connexion Neo4j ===\n'))
        
        try:
            # Test de connexion
            self.stdout.write('1. Test de connexion...')
            driver = Neo4jService.get_driver()
            with driver.session() as session:
                result = session.run("RETURN 1 as test")
                record = result.single()
                if record['test'] == 1:
                    self.stdout.write(self.style.SUCCESS('   [OK] Connexion reussie!'))
            self.stdout.write('')
            
            # Test création client
            self.stdout.write('2. Test creation d\'un client...')
            if Neo4jService.create_client_node(999, 'Test Client', 'test@example.com'):
                self.stdout.write(self.style.SUCCESS('   [OK] Client cree'))
            self.stdout.write('')
            
            # Test création produit
            self.stdout.write('3. Test creation de produits...')
            products = [
                (1, 'Produit Test 1', 1, 'Categorie Test'),
                (2, 'Produit Test 2', 1, 'Categorie Test'),
                (3, 'Produit Test 3', 2, 'Autre Categorie'),
            ]
            for prod_id, name, cat_id, cat_name in products:
                if Neo4jService.create_product_node(prod_id, name, cat_id, cat_name):
                    self.stdout.write(f'   [OK] Produit {prod_id} cree')
            self.stdout.write('')
            
            # Test enregistrement d'achat
            self.stdout.write('4. Test enregistrement d\'achats...')
            purchases = [
                (999, 1),  # Client 999 achète produit 1
                (999, 2),  # Client 999 achète produit 2
            ]
            for client_id, product_id in purchases:
                if Neo4jService.record_purchase(client_id, product_id):
                    self.stdout.write(f'   [OK] Achat enregistre: Client {client_id} -> Produit {product_id}')
            self.stdout.write('')
            
            # Test recommandations
            self.stdout.write('5. Test generation de recommandations...')
            recommendations = Neo4jService.get_recommendations(999, limit=5)
            if recommendations:
                self.stdout.write(self.style.SUCCESS(f'   [OK] {len(recommendations)} recommandations generees'))
                for rec in recommendations:
                    self.stdout.write(f'      - Produit {rec["product_id"]}: score {rec["score"]} ({rec["source"]})')
            else:
                self.stdout.write('   [INFO] Aucune recommandation (normal pour un nouveau client)')
            self.stdout.write('')
            
            # Test produits similaires
            self.stdout.write('6. Test recherche de produits similaires...')
            similar = Neo4jService.get_similar_products(1, limit=3)
            if similar:
                self.stdout.write(self.style.SUCCESS(f'   [OK] {len(similar)} produits similaires trouves'))
                for prod_id in similar:
                    self.stdout.write(f'      - Produit {prod_id}')
            else:
                self.stdout.write('   [INFO] Aucun produit similaire (normal pour un nouveau produit)')
            self.stdout.write('')
            
            self.stdout.write(self.style.SUCCESS('\n=== Tous les tests sont passes! Neo4j est pret a etre utilise. ===\n'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n[ERREUR] {str(e)}'))
            self.stdout.write(self.style.WARNING('\nVerifiez que:'))
            self.stdout.write(self.style.WARNING('  1. Neo4j est demarre'))
            self.stdout.write(self.style.WARNING('  2. Les parametres dans settings.py sont corrects'))
            self.stdout.write(self.style.WARNING('  3. Le mot de passe Neo4j est correct'))
            raise

