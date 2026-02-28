"""
Commande pour mettre à jour l'image du MacBook Pro 16"
"""
from django.core.management.base import BaseCommand
from shop.models import Produit
from django.core.files import File
from pathlib import Path
from commerce import settings


class Command(BaseCommand):
    help = 'Met à jour l\'image du MacBook Pro 16" avec mackbock16.png'

    def handle(self, *args, **options):
        try:
            # Trouver le produit
            produit = Produit.objects.get(nom_produit='MacBook Pro 16"')
            
            # Chemin de la nouvelle image
            image_path = Path(settings.BASE_DIR) / 'shop' / 'templates' / 'shop' / 'image' / 'mackbock16.png'
            
            if not image_path.exists():
                self.stdout.write(self.style.ERROR(f'Fichier non trouvé: {image_path}'))
                return
            
            # Supprimer l'ancienne image si elle existe
            if produit.image_url:
                produit.image_url.delete(save=False)
            
            # Ajouter la nouvelle image
            with image_path.open('rb') as f:
                produit.image_url.save('mackbock16.png', File(f), save=True)
            
            self.stdout.write(self.style.SUCCESS(f'Image mise à jour pour {produit.nom_produit}'))
            self.stdout.write(f'Nouvelle image: {produit.image_url.name}')
            
        except Produit.DoesNotExist:
            self.stdout.write(self.style.ERROR('Produit "MacBook Pro 16"" non trouvé'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Erreur: {e}'))

