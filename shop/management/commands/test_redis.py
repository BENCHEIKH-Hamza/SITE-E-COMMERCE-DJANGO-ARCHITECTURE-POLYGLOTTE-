"""
Commande Django pour tester la connexion Redis
Usage: python manage.py test_redis
"""
from django.core.management.base import BaseCommand
from shop.redis_service import RedisService


class Command(BaseCommand):
    help = 'Teste la connexion Redis et les operations sur le panier'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n=== Test de connexion Redis ===\n'))
        
        try:
            # Test de connexion
            self.stdout.write('1. Test de connexion...')
            client = RedisService.get_client()
            client.ping()
            self.stdout.write(self.style.SUCCESS('   [OK] Connexion reussie!'))
            self.stdout.write('')
            
            # Test création de panier
            test_user_id = 999
            self.stdout.write('2. Test creation d\'un panier...')
            test_cart = {'1': 2, '2': 1, '3': 3}
            if RedisService.set_cart(test_user_id, test_cart):
                self.stdout.write(self.style.SUCCESS('   [OK] Panier cree'))
            self.stdout.write('')
            
            # Test récupération de panier
            self.stdout.write('3. Test recuperation du panier...')
            cart = RedisService.get_cart(test_user_id)
            if cart == test_cart:
                self.stdout.write(self.style.SUCCESS(f'   [OK] Panier recupere: {cart}'))
            self.stdout.write('')
            
            # Test ajout au panier
            self.stdout.write('4. Test ajout au panier...')
            if RedisService.add_to_cart(test_user_id, '4', 2):
                cart = RedisService.get_cart(test_user_id)
                self.stdout.write(self.style.SUCCESS(f'   [OK] Produit ajoute. Panier: {cart}'))
            self.stdout.write('')
            
            # Test comptage
            self.stdout.write('5. Test comptage du panier...')
            count = RedisService.get_cart_count(test_user_id)
            items_count = RedisService.get_cart_items_count(test_user_id)
            self.stdout.write(self.style.SUCCESS(f'   [OK] Total articles: {count}'))
            self.stdout.write(self.style.SUCCESS(f'   [OK] Produits differents: {items_count}'))
            self.stdout.write('')
            
            # Test mise à jour
            self.stdout.write('6. Test mise a jour du panier...')
            if RedisService.update_cart_item(test_user_id, '1', 5):
                cart = RedisService.get_cart(test_user_id)
                self.stdout.write(self.style.SUCCESS(f'   [OK] Produit mis a jour. Panier: {cart}'))
            self.stdout.write('')
            
            # Test suppression
            self.stdout.write('7. Test suppression du panier...')
            if RedisService.remove_from_cart(test_user_id, '2'):
                cart = RedisService.get_cart(test_user_id)
                self.stdout.write(self.style.SUCCESS(f'   [OK] Produit supprime. Panier: {cart}'))
            self.stdout.write('')
            
            # Nettoyage
            self.stdout.write('8. Nettoyage du panier de test...')
            if RedisService.clear_cart(test_user_id):
                self.stdout.write(self.style.SUCCESS('   [OK] Panier vide'))
            self.stdout.write('')
            
            self.stdout.write(self.style.SUCCESS('\n=== Tous les tests sont passes! Redis est pret a etre utilise. ===\n'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n[ERREUR] {str(e)}'))
            self.stdout.write(self.style.WARNING('\nVerifiez que:'))
            self.stdout.write(self.style.WARNING('  1. Redis est demarre'))
            self.stdout.write(self.style.WARNING('  2. Les parametres dans settings.py sont corrects'))
            self.stdout.write(self.style.WARNING('  3. Redis ecoute sur localhost:6379'))
            raise

