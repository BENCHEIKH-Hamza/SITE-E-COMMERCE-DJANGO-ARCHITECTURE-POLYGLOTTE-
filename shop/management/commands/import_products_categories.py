"""
Commande pour importer les images comme produits avec leurs catégories
"""
import os
from decimal import Decimal
from pathlib import Path
from django.core.files import File
from django.core.management.base import BaseCommand
from shop.models import Categorie, Marque, Produit
from commerce import settings


class Command(BaseCommand):
    help = "Importe les images comme produits avec leurs catégories (AirPods, Phone, Computer)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            type=str,
            default=str(Path(settings.BASE_DIR) / "shop" / "templates" / "shop" / "image"),
            help="Dossier source des images à importer.",
        )
        parser.add_argument(
            "--price",
            type=str,
            default="99.99",
            help="Prix par défaut pour les produits créés.",
        )
        parser.add_argument(
            "--quantity",
            type=int,
            default=10,
            help="Quantité par défaut pour les produits créés.",
        )

    def handle(self, *args, **options):
        images_dir = Path(options["images_dir"])
        price = Decimal(options["price"])
        quantity = int(options["quantity"])

        if not images_dir.exists():
            self.stderr.write(f"Dossier introuvable : {images_dir}")
            return

        # Créer les catégories
        categorie_airpods, _ = Categorie.objects.get_or_create(
            nom_categorie="AirPods",
            defaults={"description": "Écouteurs sans fil et accessoires audio", "est_active": True}
        )
        categorie_phone, _ = Categorie.objects.get_or_create(
            nom_categorie="Phone",
            defaults={"description": "Téléphones et smartphones", "est_active": True}
        )
        categorie_computer, _ = Categorie.objects.get_or_create(
            nom_categorie="Computer",
            defaults={"description": "Ordinateurs et accessoires informatiques", "est_active": True}
        )
        
        # Créer les marques
        marque_apple, _ = Marque.objects.get_or_create(
            nom_marque="Apple",
            defaults={"description": "Apple Inc.", "est_active": True}
        )
        marque_samsung, _ = Marque.objects.get_or_create(
            nom_marque="Samsung",
            defaults={"description": "Samsung Electronics", "est_active": True}
        )
        marque_generique, _ = Marque.objects.get_or_create(
            nom_marque="Générique",
            defaults={"description": "Marque générique", "est_active": True}
        )

        # Mapping des images vers catégories et noms de produits
        image_mapping = {
            # AirPods
            'airpods1.png': {'nom': 'AirPods Pro', 'categorie': categorie_airpods, 'marque': marque_apple, 'prix': Decimal('249.99')},
            'airpods2.png': {'nom': 'AirPods 3ème génération', 'categorie': categorie_airpods, 'marque': marque_apple, 'prix': Decimal('179.99')},
            
            # Phones (iPhones)
            '11promax.webp': {'nom': 'iPhone 11 Pro Max', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('999.99')},
            '12promax.avif': {'nom': 'iPhone 12 Pro Max', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('1099.99')},
            '13.png': {'nom': 'iPhone 13', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('799.99')},
            '14pro.jpg': {'nom': 'iPhone 14 Pro', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('999.99')},
            '15pro.webp': {'nom': 'iPhone 15 Pro', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('1199.99')},
            '15promax.webp': {'nom': 'iPhone 15 Pro Max', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('1299.99')},
            '16.avif': {'nom': 'iPhone 16', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('899.99')},
            '16pro.webp': {'nom': 'iPhone 16 Pro', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('1199.99')},
            '17.webp': {'nom': 'iPhone 17', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('999.99')},
            '17pro.jpg': {'nom': 'iPhone 17 Pro', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('1299.99')},
            '17promax.webp': {'nom': 'iPhone 17 Pro Max', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('1399.99')},
            'applewatch.png': {'nom': 'Apple Watch Series 9', 'categorie': categorie_phone, 'marque': marque_apple, 'prix': Decimal('399.99')},
            
            # Computers (MacBooks)
            'mackair12.png': {'nom': 'MacBook Air M2', 'categorie': categorie_computer, 'marque': marque_apple, 'prix': Decimal('1199.99')},
            'mackair13.png': {'nom': 'MacBook Air M3', 'categorie': categorie_computer, 'marque': marque_apple, 'prix': Decimal('1299.99')},
            'mackbock16.png': {'nom': 'MacBook Pro 16"', 'categorie': categorie_computer, 'marque': marque_apple, 'prix': Decimal('2499.99')},
        }

        media_prod_dir = Path(settings.MEDIA_ROOT) / "produits"
        media_prod_dir.mkdir(parents=True, exist_ok=True)

        created = 0
        updated = 0
        skipped = 0

        for image_path in sorted(images_dir.iterdir()):
            if image_path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif"}:
                continue

            image_name = image_path.name

            # Vérifier si l'image est dans le mapping
            if image_name in image_mapping:
                product_info = image_mapping[image_name]
                product_name = product_info['nom']
                categorie = product_info['categorie']
                marque = product_info['marque']
                product_price = product_info['prix']
            else:
                # Par défaut si l'image n'est pas dans le mapping
                product_name = image_path.stem.replace("_", " ").replace("-", " ").strip()
                categorie = categorie_computer  # Catégorie par défaut
                marque = marque_generique
                product_price = price

            # Éviter les doublons par nom de produit
            produit, created_flag = Produit.objects.update_or_create(
                nom_produit=product_name,
                defaults={
                    'prix': product_price,
                    'quantite_stock': quantity,
                    'categorie': categorie,
                    'marque': marque,
                    'est_disponible': True,
                }
            )

            # Ajouter l'image si elle n'existe pas déjà
            if not produit.image_url or not produit.image_url.name:
                with image_path.open("rb") as f:
                    produit.image_url.save(image_name, File(f), save=True)

            if created_flag:
                created += 1
                self.stdout.write(f"Créé : {product_name} ({categorie.nom_categorie})")
            else:
                updated += 1
                self.stdout.write(f"Mis à jour : {product_name} ({categorie.nom_categorie})")

        self.stdout.write(self.style.SUCCESS(
            f"\nImport terminé. Créés: {created}, Mis à jour: {updated}, Ignorés: {skipped}"
        ))
        self.stdout.write(f"\nCatégories créées: AirPods, Phone, Computer")
        self.stdout.write(f"Marques créées: Apple, Samsung, Générique")

