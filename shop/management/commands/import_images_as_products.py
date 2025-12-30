import os
from decimal import Decimal
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand

from shop.models import Categorie, Marque, Produit
from commerce import settings


class Command(BaseCommand):
    help = "Importe chaque image statique comme produit (catégorie et marque par défaut)."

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
            default="0.00",
            help="Prix par défaut pour les produits créés.",
        )
        parser.add_argument(
            "--quantity",
            type=int,
            default=0,
            help="Quantité par défaut pour les produits créés.",
        )

    def handle(self, *args, **options):
        images_dir = Path(options["images_dir"])
        price = Decimal(options["price"])
        quantity = int(options["quantity"])

        if not images_dir.exists():
            self.stderr.write(f"Dossier introuvable : {images_dir}")
            return

        # Catégorie et marque par défaut
        categorie, _ = Categorie.objects.get_or_create(
            nom_categorie="Divers", defaults={"description": "Import automatique"}
        )
        marque, _ = Marque.objects.get_or_create(
            nom_marque="Générique", defaults={"description": "Import automatique"}
        )

        media_prod_dir = Path(settings.MEDIA_ROOT) / "produits"
        media_prod_dir.mkdir(parents=True, exist_ok=True)

        created = 0
        skipped = 0

        for image_path in sorted(images_dir.iterdir()):
            if image_path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
                continue

            # Nom du produit basé sur le nom de fichier sans extension
            product_name = image_path.stem.replace("_", " ").replace("-", " ").strip()
            if not product_name:
                product_name = image_path.name

            # Éviter les doublons par nom de produit
            if Produit.objects.filter(nom_produit=product_name).exists():
                skipped += 1
                continue

            produit = Produit(
                nom_produit=product_name,
                prix=price,
                quantite_stock=quantity,
                categorie=categorie,
                marque=marque,
                est_disponible=True,
            )
            with image_path.open("rb") as f:
                produit.image_url.save(image_path.name, File(f), save=True)

            created += 1
            self.stdout.write(f"Créé : {produit.nom_produit}")

        self.stdout.write(self.style.SUCCESS(f"Import terminé. Créés: {created}, ignorés: {skipped}"))

