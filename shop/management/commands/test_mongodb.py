"""
Commande Django pour tester la connexion MongoDB
Usage: python manage.py test_mongodb
"""
from django.core.management.base import BaseCommand
from shop.mongodb_service import MongoDBService


class Command(BaseCommand):
    help = 'Teste la connexion MongoDB et crée une collection de test'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n=== Test de connexion MongoDB ===\n'))
        
        try:
            # Tester la connexion
            self.stdout.write('1. Test de connexion...')
            client = MongoDBService.get_client()
            self.stdout.write(self.style.SUCCESS('   [OK] Connexion reussie!'))
            
            # Obtenir la base de données
            self.stdout.write('\n2. Acces a la base de donnees...')
            db = MongoDBService.get_database()
            db_name = db.name
            self.stdout.write(self.style.SUCCESS(f'   [OK] Base de donnees: {db_name}'))
            
            # Lister les collections existantes
            self.stdout.write('\n3. Collections existantes:')
            collections = db.list_collection_names()
            if collections:
                for coll in collections:
                    count = db[coll].count_documents({})
                    self.stdout.write(f'   - {coll}: {count} document(s)')
            else:
                self.stdout.write(self.style.WARNING('   (Aucune collection)'))
            
            # Tester la création d'une commande de test
            self.stdout.write('\n4. Test de création d\'une commande...')
            test_order = {
                'client_id': 999,
                'client_email': 'test@example.com',
                'client_name': 'Test Client',
                'adresse': {
                    'rue': '123 Rue Test',
                    'ville': 'Casablanca',
                    'code_postal': '20000',
                    'pays': 'Maroc'
                },
                'items': [
                    {
                        'produit_id': 1,
                        'produit_nom': 'Produit Test',
                        'quantite': 2,
                        'prix_unitaire': 99.99,
                        'sous_total': 199.98
                    }
                ],
                'montant_total': 199.98,
                'frais_livraison': 30.00,
                'etat': 'En attente',
            }
            
            order_id = MongoDBService.create_order(test_order)
            self.stdout.write(self.style.SUCCESS(f'   [OK] Commande de test creee avec ID: {order_id}'))
            
            # Vérifier que la commande existe
            self.stdout.write('\n5. Verification de la commande creee...')
            order = MongoDBService.get_order_by_id(order_id)
            if order:
                self.stdout.write(self.style.SUCCESS(f'   [OK] Commande trouvee: #{str(order_id)[:8]}'))
                self.stdout.write(f'   - Client: {order.get("client_name")}')
                self.stdout.write(f'   - Montant: {order.get("montant_final")} DH')
                self.stdout.write(f'   - Etat: {order.get("etat")}')
            else:
                self.stdout.write(self.style.ERROR('   [ERREUR] Commande non trouvee'))
            
            # Nettoyer la commande de test (optionnel)
            self.stdout.write('\n6. Nettoyage de la commande de test...')
            collection = MongoDBService.get_orders_collection()
            collection.delete_one({'_id': order_id})
            self.stdout.write(self.style.SUCCESS('   [OK] Commande de test supprimee'))
            
            self.stdout.write(self.style.SUCCESS('\n=== Tous les tests sont passes! MongoDB est pret a etre utilise. ===\n'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n[ERREUR] {str(e)}'))
            self.stdout.write(self.style.WARNING('\nVerifiez que:'))
            self.stdout.write(self.style.WARNING('  1. MongoDB est demarre'))
            self.stdout.write(self.style.WARNING('  2. Les parametres dans settings.py sont corrects'))
            self.stdout.write(self.style.WARNING('  3. MongoDB ecoute sur localhost:27017'))
            raise

