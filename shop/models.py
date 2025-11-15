from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal


class Client(AbstractUser):
    """Modèle Client étendu de AbstractUser"""
    telephone = models.CharField(max_length=20, blank=True, null=True)
    date_derniere_connexion = models.DateTimeField(null=True, blank=True)
    est_actif = models.BooleanField(default=True)
    
    # Correction du conflit avec auth.User
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='client_set',
        blank=True,
        verbose_name='groups',
        help_text='The groups this user belongs to.'
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='client_set',
        blank=True,
        verbose_name='user permissions',
        help_text='Specific permissions for this user.'
    )
    
    class Meta:
        db_table = 'client'
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class AdresseClient(models.Model):
    """Adresses de livraison des clients"""
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='adresses')
    rue = models.CharField(max_length=255)
    ville = models.CharField(max_length=100)
    code_postal = models.CharField(max_length=20)
    pays = models.CharField(max_length=100, default='Maroc')
    est_principale = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'adresse_client'
        verbose_name = 'Adresse Client'
        verbose_name_plural = 'Adresses Clients'
    
    def __str__(self):
        return f"{self.rue}, {self.ville}"


class Notification(models.Model):
    """Notifications envoyées aux clients"""
    TYPE_CHOICES = [
        ('commande', 'Commande'),
        ('paiement', 'Paiement'),
        ('livraison', 'Livraison'),
        ('promotion', 'Promotion'),
        ('systeme', 'Système'),
    ]
    
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    type_notification = models.CharField(max_length=50, choices=TYPE_CHOICES)
    date_envoi = models.DateTimeField(auto_now_add=True)
    est_lu = models.BooleanField(default=False)
    date_lecture = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'notification'
        ordering = ['-date_envoi']
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
    
    def __str__(self):
        return f"{self.type_notification} - {self.client}"

class Categorie(models.Model):
    """Catégories de produits"""
    nom_categorie = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    image_url = models.ImageField(upload_to='categories/', blank=True, null=True)
    est_active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'categorie'
        verbose_name = 'Catégorie'
        verbose_name_plural = 'Catégories'
    
    def __str__(self):
        return self.nom_categorie


class Marque(models.Model):
    """Marques des produits"""
    nom_marque = models.CharField(max_length=100, unique=True)
    pays_origine = models.CharField(max_length=100, blank=True, null=True)
    logo_url = models.ImageField(upload_to='marques/', blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    est_active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'marque'
        verbose_name = 'Marque'
        verbose_name_plural = 'Marques'
    
    def __str__(self):
        return self.nom_marque


class Produit(models.Model):
    """Catalogue des produits"""
    nom_produit = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    prix = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    quantite_stock = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )
    categorie = models.ForeignKey(Categorie, on_delete=models.RESTRICT, related_name='produits')
    marque = models.ForeignKey(Marque, on_delete=models.RESTRICT, related_name='produits')
    image_url = models.ImageField(upload_to='produits/', blank=True, null=True)
    est_disponible = models.BooleanField(default=True)
    date_ajout = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'produit'
        verbose_name = 'Produit'
        verbose_name_plural = 'Produits'
    
    def __str__(self):
        return self.nom_produit
    
    @property
    def note_moyenne(self):
        """Calcule la note moyenne du produit"""
        avis = self.avis.all()
        if avis:
            return sum([a.note for a in avis]) / len(avis)
        return 0


class Stock(models.Model):
    """Gestion détaillée du stock"""
    produit = models.OneToOneField(Produit, on_delete=models.CASCADE, related_name='stock_detail')
    quantite_disponible = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )
    quantite_reservee = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )
    seuil_alerte = models.IntegerField(default=10)
    date_derniere_maj = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'stock'
        verbose_name = 'Stock'
        verbose_name_plural = 'Stocks'
    
    def __str__(self):
        return f"Stock - {self.produit.nom_produit}"
    
    @property
    def est_en_rupture(self):
        return self.quantite_disponible <= 0
    
    @property
    def est_en_alerte(self):
        return self.quantite_disponible <= self.seuil_alerte



class LivraisonFournisseur(models.Model):
    """Livraisons des fournisseurs"""
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='livraisons')
    date_livraison = models.DateField()
    quantite_livree = models.IntegerField(validators=[MinValueValidator(1)])
    nom_fournisseur = models.CharField(max_length=150, blank=True, null=True)
    note_evaluation = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        blank=True,
        null=True
    )
    commentaire = models.TextField(blank=True, null=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'livraison_fournisseur'
        ordering = ['-date_livraison']
        verbose_name = 'Livraison Fournisseur'
        verbose_name_plural = 'Livraisons Fournisseurs'
    
    def __str__(self):
        return f"Livraison {self.produit.nom_produit} - {self.date_livraison}"


class Panier(models.Model):
    """Panier d'achat des clients"""
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='panier')
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    quantite = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    date_ajout = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'panier'
        unique_together = ('client', 'produit')
        verbose_name = 'Panier'
        verbose_name_plural = 'Paniers'
    
    def __str__(self):
        return f"{self.client} - {self.produit.nom_produit}"
    
    @property
    def sous_total(self):
        return self.produit.prix * self.quantite


class EtatCmd(models.Model):
    """États possibles d'une commande"""
    ETATS_CHOICES = [
        ('En attente', 'En attente'),
        ('Validée', 'Validée'),
        ('Expédiée', 'Expédiée'),
        ('Livrée', 'Livrée'),
        ('Annulée', 'Annulée'),
        ('Retournée', 'Retournée'),
    ]
    
    libelle_etat = models.CharField(max_length=50, unique=True, choices=ETATS_CHOICES)
    description = models.TextField(blank=True, null=True)
    
    class Meta:
        db_table = 'etat_cmd'
        verbose_name = 'État Commande'
        verbose_name_plural = 'États Commandes'
    
    def __str__(self):
        return self.libelle_etat



class Commande(models.Model):
    """Commandes passées par les clients"""
    client = models.ForeignKey(Client, on_delete=models.RESTRICT, related_name='commandes')
    adresse = models.ForeignKey(AdresseClient, on_delete=models.RESTRICT)
    etat = models.ForeignKey(EtatCmd, on_delete=models.RESTRICT)
    date_commande = models.DateTimeField(auto_now_add=True)
    montant_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    frais_livraison = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    date_livraison_estimee = models.DateField(null=True, blank=True)
    date_livraison_reelle = models.DateField(null=True, blank=True)
    
    class Meta:
        db_table = 'commande'
        ordering = ['-date_commande']
        verbose_name = 'Commande'
        verbose_name_plural = 'Commandes'
    
    def __str__(self):
        return f"Commande #{self.id} - {self.client}"
    
    @property
    def montant_final(self):
        return self.montant_total + self.frais_livraison


class ItemCommande(models.Model):
    """Items d'une commande"""
    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name='items')
    produit = models.ForeignKey(Produit, on_delete=models.RESTRICT)
    quantite = models.IntegerField(validators=[MinValueValidator(1)])
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        db_table = 'item_commande'
        verbose_name = 'Item Commande'
        verbose_name_plural = 'Items Commandes'
    
    def __str__(self):
        return f"{self.produit.nom_produit} x {self.quantite}"
    
    @property
    def sous_total(self):
        return self.prix_unitaire * self.quantite



class Paiement(models.Model):
    """Paiements effectués pour les commandes"""
    METHODE_CHOICES = [
        ('Carte bancaire', 'Carte bancaire'),
        ('PayPal', 'PayPal'),
        ('Virement', 'Virement'),
        ('Espèces', 'Espèces'),
    ]
    
    STATUT_CHOICES = [
        ('En attente', 'En attente'),
        ('Validé', 'Validé'),
        ('Échoué', 'Échoué'),
        ('Remboursé', 'Remboursé'),
    ]
    
    commande = models.OneToOneField(Commande, on_delete=models.RESTRICT, related_name='paiement')
    date_paiement = models.DateTimeField(auto_now_add=True)
    montant_paye = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    methode_paiement = models.CharField(max_length=50, choices=METHODE_CHOICES)
    statut_paiement = models.CharField(max_length=50, choices=STATUT_CHOICES, default='En attente')
    transaction_id = models.CharField(max_length=100, unique=True, blank=True, null=True)
    
    class Meta:
        db_table = 'paiement'
        verbose_name = 'Paiement'
        verbose_name_plural = 'Paiements'
    
    def __str__(self):
        return f"Paiement #{self.id} - {self.commande}"


class Facture(models.Model):
    """Factures générées après paiement"""
    paiement = models.OneToOneField(Paiement, on_delete=models.RESTRICT, related_name='facture')
    numero_facture = models.CharField(max_length=50, unique=True)
    date_facture = models.DateTimeField(auto_now_add=True)
    montant_facture = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    fichier_pdf_url = models.FileField(upload_to='factures/', blank=True, null=True)
    
    class Meta:
        db_table = 'facture'
        ordering = ['-date_facture']
        verbose_name = 'Facture'
        verbose_name_plural = 'Factures'
    
    def __str__(self):
        return f"Facture {self.numero_facture}"
    
    def save(self, *args, **kwargs):
        if not self.numero_facture:
            # Générer un numéro de facture unique
            self.numero_facture = f"FAC-{timezone.now().strftime('%Y%m%d')}-{self.id or ''}"
        super().save(*args, **kwargs)


class Avis(models.Model):
    """Avis et évaluations des clients sur les produits"""
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='avis')
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='avis')
    note = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    commentaire = models.TextField(blank=True, null=True)
    date_avis = models.DateTimeField(auto_now_add=True)
    est_verifie = models.BooleanField(default=False)
    est_visible = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'avis'
        unique_together = ('client', 'produit')
        ordering = ['-date_avis']
        verbose_name = 'Avis'
        verbose_name_plural = 'Avis'
    
    def __str__(self):
        return f"Avis de {self.client} sur {self.produit}"



class HistoriqueRecommandation(models.Model):
    """Historique des recommandations de produits aux clients"""
    SOURCE_CHOICES = [
        ('Historique achat', 'Historique achat'),
        ('Produits similaires', 'Produits similaires'),
        ('Populaire', 'Populaire'),
        ('Promotion', 'Promotion'),
        ('IA', 'Intelligence Artificielle'),
    ]
    
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='recommandations')
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='recommandations')
    score_recommandation = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        blank=True,
        null=True
    )
    source_recommandation = models.CharField(max_length=100, choices=SOURCE_CHOICES)
    date_recommandation = models.DateTimeField(auto_now_add=True)
    a_ete_clique = models.BooleanField(default=False)
    date_clic = models.DateTimeField(null=True, blank=True)
    a_ete_achete = models.BooleanField(default=False)
    date_achat = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'historique_recommandation'
        ordering = ['-date_recommandation']
        verbose_name = 'Historique Recommandation'
        verbose_name_plural = 'Historique Recommandations'
        indexes = [
            models.Index(fields=['client', 'produit']),
            models.Index(fields=['source_recommandation']),
            models.Index(fields=['a_ete_clique']),
            models.Index(fields=['a_ete_achete']),
        ]
    
    def __str__(self):
        return f"Recommandation: {self.produit} → {self.client}"
    
    def marquer_comme_clique(self):
        """Marque la recommandation comme cliquée"""
        self.a_ete_clique = True
        self.date_clic = timezone.now()
        self.save()
    
    def marquer_comme_achete(self):
        """Marque la recommandation comme achetée"""
        self.a_ete_achete = True
        self.date_achat = timezone.now()
        self.save()
