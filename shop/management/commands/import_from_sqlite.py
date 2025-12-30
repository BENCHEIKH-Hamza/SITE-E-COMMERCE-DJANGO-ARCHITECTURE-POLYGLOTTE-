import sqlite3
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand

from shop.models import Produit, Categorie, Marque


class Command(BaseCommand):
    help = "Importe les produits depuis db.sqlite3 vers MySQL"

    def add_arguments(self, parser):
        parser.add_argument(
            "--sqlite-db",
            type=str,
            default="db.sqlite3",
            help="Chemin vers le fichier SQLite source",
        )

    def handle(self, *args, **options):
        sqlite_path = Path(options["sqlite_db"])
        
        if not sqlite_path.exists():
            self.stderr.write(f"Fichier SQLite introuvable : {sqlite_path}")
            return

        conn = sqlite3.connect(str(sqlite_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Créer les catégories de base
        cat_tshirt, _ = Categorie.objects.get_or_create(
            nom_categorie="T-shirts", defaults={"description": "T-shirts et hauts"}
        )
        cat_tenues, _ = Categorie.objects.get_or_create(
            nom_categorie="Tenues", defaults={"description": "Tenues complètes"}
        )
        cat_chaussures, _ = Categorie.objects.get_or_create(
            nom_categorie="Chaussures", defaults={"description": "Chaussures et baskets"}
        )
        cat_divers, _ = Categorie.objects.get_or_create(
            nom_categorie="Divers", defaults={"description": "Autres produits"}
        )

        # Créer une marque par défaut
        marque_default, _ = Marque.objects.get_or_create(
            nom_marque="Générique", defaults={"description": "Marque générique"}
        )

        # Mapping des catégories
        categorie_map = {
            1: cat_tshirt,
            2: cat_tenues,
            3: cat_chaussures,
        }

        try:
            cursor.execute("SELECT * FROM Produits")
            rows = cursor.fetchall()
            
            created = 0
            updated = 0

            for row in rows:
                id_produit = row["id_produit"]
                nom_produit = row["nom_produit"]
                description = row.get("description") or ""
                prix = Decimal(str(row["prix"]))
                quantite_stock = row.get("quantite_stock", 0)
                id_categorie = row.get("id_categorie", 4)  # Default à Divers
                image_url = row.get("image_url") or ""
                est_disponible = bool(row.get("est_disponible", True))

                # Sélectionner la catégorie
                categorie = categorie_map.get(id_categorie, cat_divers)

                # Créer ou mettre à jour le produit
                produit, created_flag = Produit.objects.update_or_create(
                    id=id_produit,
                    defaults={
                        "nom_produit": nom_produit,
                        "description": description,
                        "prix": prix,
                        "quantite_stock": quantite_stock,
                        "categorie": categorie,
                        "marque": marque_default,
                        "est_disponible": est_disponible,
                    }
                )

                if created_flag:
                    created += 1
                    self.stdout.write(f"Créé : {nom_produit}")
                else:
                    updated += 1
                    self.stdout.write(f"Mis à jour : {nom_produit}")

            self.stdout.write(
                self.style.SUCCESS(
                    f"Import terminé. Créés: {created}, Mis à jour: {updated}"
                )
            )

        except sqlite3.Error as e:
            self.stderr.write(f"Erreur SQLite : {e}")
        finally:
            conn.close()

