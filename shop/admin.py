from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import (
    Client, AdresseClient, Notification, Categorie, Marque,
    Produit, Stock, LivraisonFournisseur, Panier, EtatCmd,
    Commande, ItemCommande, Paiement, Facture, Avis,
    HistoriqueRecommandation
)


# ====================================================================
# ADMIN: Client (Utilisateur personnalisé)  hamza
# ====================================================================
@admin.register(Client)
class ClientAdmin(UserAdmin):
    """Administration des clients"""
    list_display = ['username', 'email', 'first_name', 'last_name', 'telephone', 'est_actif', 'date_joined']
    list_filter = ['est_actif', 'date_joined', 'is_staff']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'telephone']
    ordering = ['-date_joined']
    
    # Ajouter les champs personnalisés dans les fieldsets
    fieldsets = UserAdmin.fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('telephone', 'date_derniere_connexion')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('telephone', 'email', 'first_name', 'last_name')
        }),
    )


# ====================================================================
# INLINE ADMIN: AdresseClient
# ====================================================================
class AdresseClientInline(admin.TabularInline):
    """Inline pour afficher les adresses dans le profil client"""
    model = AdresseClient
    extra = 1
    fields = ['rue', 'ville', 'code_postal', 'pays', 'est_principale']


# ====================================================================
# ADMIN: AdresseClient
# ====================================================================
@admin.register(AdresseClient)
class AdresseClientAdmin(admin.ModelAdmin):
    """Administration des adresses clients"""
    list_display = ['client', 'ville', 'pays', 'code_postal', 'est_principale', 'date_creation']
    list_filter = ['pays', 'ville', 'est_principale']
    search_fields = ['client__username', 'client__email', 'ville', 'rue']
    date_hierarchy = 'date_creation'


# ====================================================================
# ADMIN: Notification
# ====================================================================
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Administration des notifications"""
    list_display = ['client', 'type_notification', 'message_court', 'est_lu', 'date_envoi']
    list_filter = ['type_notification', 'est_lu', 'date_envoi']
    search_fields = ['client__username', 'message']
    date_hierarchy = 'date_envoi'
    readonly_fields = ['date_envoi', 'date_lecture']
    
    def message_court(self, obj):
        """Affiche un aperçu du message"""
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    message_court.short_description = 'Message'
    
    actions = ['marquer_comme_lu']
    
    def marquer_comme_lu(self, request, queryset):
        """Action pour marquer les notifications comme lues"""
        from django.utils import timezone
        queryset.update(est_lu=True, date_lecture=timezone.now())
    marquer_comme_lu.short_description = "Marquer comme lu"


# ====================================================================
# ADMIN: Categorie
# ====================================================================
@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    """Administration des catégories"""
    list_display = ['nom_categorie', 'nombre_produits', 'est_active', 'date_creation']
    list_filter = ['est_active', 'date_creation']
    search_fields = ['nom_categorie', 'description']
    prepopulated_fields = {}
    
    def nombre_produits(self, obj):
        """Affiche le nombre de produits dans la catégorie"""
        return obj.produits.count()
    nombre_produits.short_description = 'Nb Produits'


# ====================================================================
# ADMIN: Marque
# ====================================================================
@admin.register(Marque)
class MarqueAdmin(admin.ModelAdmin):
    """Administration des marques"""
    list_display = ['nom_marque', 'pays_origine', 'nombre_produits', 'est_active', 'date_creation']
    list_filter = ['est_active', 'pays_origine', 'date_creation']
    search_fields = ['nom_marque', 'pays_origine']
    
    def nombre_produits(self, obj):
        """Affiche le nombre de produits de la marque"""
        return obj.produits.count()
    nombre_produits.short_description = 'Nb Produits'


# ====================================================================
# INLINE ADMIN: Stock
# ====================================================================
class StockInline(admin.StackedInline):
    """Inline pour gérer le stock depuis la page produit"""
    model = Stock
    can_delete = False
    fields = ['quantite_disponible', 'quantite_reservee', 'seuil_alerte']
    extra = 0


# ====================================================================
# ADMIN: Produit
# ====================================================================
@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    """Administration des produits"""
    list_display = [
        'nom_produit', 'prix_format', 'categorie', 'marque', 
        'quantite_stock', 'statut_stock', 'est_disponible', 'note_moyenne_display'
    ]
    list_filter = ['est_disponible', 'categorie', 'marque', 'date_ajout']
    search_fields = ['nom_produit', 'description']
    date_hierarchy = 'date_ajout'
    readonly_fields = ['date_ajout', 'date_modification', 'note_moyenne_display']
    inlines = [StockInline]
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('nom_produit', 'description', 'prix', 'image_url')
        }),
        ('Classification', {
            'fields': ('categorie', 'marque')
        }),
        ('Stock et disponibilité', {
            'fields': ('quantite_stock', 'est_disponible')
        }),
        ('Informations système', {
            'fields': ('date_ajout', 'date_modification', 'note_moyenne_display'),
            'classes': ('collapse',)
        }),
    )
    
    def prix_format(self, obj):
        """Formate le prix avec la devise"""
        return f"{obj.prix} DH"
    prix_format.short_description = 'Prix'
    prix_format.admin_order_field = 'prix'
    
    def statut_stock(self, obj):
        """Affiche le statut du stock avec couleur"""
        if obj.quantite_stock <= 0:
            color = 'red'
            statut = '🔴 Rupture'
        elif obj.quantite_stock <= 10:
            color = 'orange'
            statut = '🟠 Alerte'
        else:
            color = 'green'
            statut = '🟢 Disponible'
        return format_html(
            '<span style="color: {};">{}</span>',
            color, statut
        )
    statut_stock.short_description = 'Statut Stock'
    
    def note_moyenne_display(self, obj):
        """Affiche la note moyenne avec étoiles"""
        note = obj.note_moyenne
        etoiles = '⭐' * int(note)
        return f"{etoiles} ({note:.1f}/5)"
    note_moyenne_display.short_description = 'Note moyenne'


# ====================================================================
# ADMIN: Stock
# ====================================================================
@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    """Administration du stock"""
    list_display = [
        'produit', 'quantite_disponible', 'quantite_reservee', 
        'seuil_alerte', 'statut', 'date_derniere_maj'
    ]
    list_filter = ['date_derniere_maj']
    search_fields = ['produit__nom_produit']
    readonly_fields = ['date_derniere_maj']
    
    def statut(self, obj):
        """Affiche le statut du stock"""
        if obj.est_en_rupture:
            return format_html('<span style="color: red;">🔴 Rupture</span>')
        elif obj.est_en_alerte:
            return format_html('<span style="color: orange;">🟠 Alerte</span>')
        return format_html('<span style="color: green;">🟢 OK</span>')
    statut.short_description = 'Statut'


# ====================================================================
# ADMIN: LivraisonFournisseur
# ====================================================================
@admin.register(LivraisonFournisseur)
class LivraisonFournisseurAdmin(admin.ModelAdmin):
    """Administration des livraisons fournisseurs"""
    list_display = [
        'produit', 'nom_fournisseur', 'quantite_livree', 
        'date_livraison', 'note_evaluation', 'date_creation'
    ]
    list_filter = ['date_livraison', 'nom_fournisseur', 'note_evaluation']
    search_fields = ['produit__nom_produit', 'nom_fournisseur']
    date_hierarchy = 'date_livraison'
    readonly_fields = ['date_creation']


# ====================================================================
# ADMIN: Panier
# ====================================================================
@admin.register(Panier)
class PanierAdmin(admin.ModelAdmin):
    """Administration des paniers"""
    list_display = ['client', 'produit', 'quantite', 'sous_total_display', 'date_ajout']
    list_filter = ['date_ajout']
    search_fields = ['client__username', 'produit__nom_produit']
    date_hierarchy = 'date_ajout'
    readonly_fields = ['sous_total_display', 'date_ajout']
    
    def sous_total_display(self, obj):
        """Affiche le sous-total"""
        return f"{obj.sous_total} DH"
    sous_total_display.short_description = 'Sous-total'


# ====================================================================
# ADMIN: EtatCmd
# ====================================================================
@admin.register(EtatCmd)
class EtatCmdAdmin(admin.ModelAdmin):
    """Administration des états de commande"""
    list_display = ['libelle_etat', 'description']
    search_fields = ['libelle_etat']


# ====================================================================
# INLINE ADMIN: ItemCommande
# ====================================================================
class ItemCommandeInline(admin.TabularInline):
    """Inline pour afficher les items dans une commande"""
    model = ItemCommande
    extra = 0
    readonly_fields = ['sous_total_display']
    fields = ['produit', 'quantite', 'prix_unitaire', 'sous_total_display']
    
    def sous_total_display(self, obj):
        return f"{obj.sous_total} DH"
    sous_total_display.short_description = 'Sous-total'


# ====================================================================
# ADMIN: Commande
# ====================================================================
@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    """Administration des commandes"""
    list_display = [
        'id', 'client', 'etat', 'montant_final_display', 
        'date_commande', 'date_livraison_estimee'
    ]
    list_filter = ['etat', 'date_commande', 'date_livraison_estimee']
    search_fields = ['client__username', 'client__email', 'id']
    date_hierarchy = 'date_commande'
    readonly_fields = ['date_commande', 'montant_final_display']
    inlines = [ItemCommandeInline]
    
    fieldsets = (
        ('Informations client', {
            'fields': ('client', 'adresse')
        }),
        ('État de la commande', {
            'fields': ('etat', 'date_commande')
        }),
        ('Montants', {
            'fields': ('montant_total', 'frais_livraison', 'montant_final_display')
        }),
        ('Livraison', {
            'fields': ('date_livraison_estimee', 'date_livraison_reelle')
        }),
    )
    
    def montant_final_display(self, obj):
        """Affiche le montant final"""
        return f"{obj.montant_final} DH"
    montant_final_display.short_description = 'Montant final'


# ====================================================================
# ADMIN: ItemCommande
# ====================================================================
@admin.register(ItemCommande)
class ItemCommandeAdmin(admin.ModelAdmin):
    """Administration des items de commande"""
    list_display = ['commande', 'produit', 'quantite', 'prix_unitaire', 'sous_total_display']
    list_filter = ['commande__date_commande']
    search_fields = ['commande__id', 'produit__nom_produit']
    
    def sous_total_display(self, obj):
        return f"{obj.sous_total} DH"
    sous_total_display.short_description = 'Sous-total'


# ====================================================================
# ADMIN: Paiement
# ====================================================================
@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    """Administration des paiements"""
    list_display = [
        'id', 'commande', 'montant_paye_display', 'methode_paiement', 
        'statut_paiement_display', 'date_paiement', 'transaction_id'
    ]
    list_filter = ['statut_paiement', 'methode_paiement', 'date_paiement']
    search_fields = ['commande__id', 'transaction_id']
    date_hierarchy = 'date_paiement'
    readonly_fields = ['date_paiement']
    
    def montant_paye_display(self, obj):
        return f"{obj.montant_paye} DH"
    montant_paye_display.short_description = 'Montant'
    
    def statut_paiement_display(self, obj):
        """Affiche le statut avec couleur"""
        colors = {
            'Validé': 'green',
            'En attente': 'orange',
            'Échoué': 'red',
            'Remboursé': 'blue'
        }
        color = colors.get(obj.statut_paiement, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.statut_paiement
        )
    statut_paiement_display.short_description = 'Statut'


# ====================================================================
# ADMIN: Facture
# ====================================================================
@admin.register(Facture)
class FactureAdmin(admin.ModelAdmin):
    """Administration des factures"""
    list_display = [
        'numero_facture', 'paiement', 'montant_facture_display', 
        'date_facture', 'fichier_disponible'
    ]
    list_filter = ['date_facture']
    search_fields = ['numero_facture', 'paiement__transaction_id']
    date_hierarchy = 'date_facture'
    readonly_fields = ['numero_facture', 'date_facture']
    
    def montant_facture_display(self, obj):
        return f"{obj.montant_facture} DH"
    montant_facture_display.short_description = 'Montant'
    
    def fichier_disponible(self, obj):
        if obj.fichier_pdf_url:
            return format_html('<span style="color: green;">✓ Oui</span>')
        return format_html('<span style="color: red;">✗ Non</span>')
    fichier_disponible.short_description = 'PDF'


# ====================================================================
# ADMIN: Avis
# ====================================================================
@admin.register(Avis)
class AvisAdmin(admin.ModelAdmin):
    """Administration des avis"""
    list_display = [
        'client', 'produit', 'note_display', 'commentaire_court', 
        'est_verifie', 'est_visible', 'date_avis'
    ]
    list_filter = ['note', 'est_verifie', 'est_visible', 'date_avis']
    search_fields = ['client__username', 'produit__nom_produit', 'commentaire']
    date_hierarchy = 'date_avis'
    readonly_fields = ['date_avis']
    
    actions = ['valider_avis', 'masquer_avis']
    
    def note_display(self, obj):
        """Affiche la note avec étoiles"""
        return '⭐' * obj.note
    note_display.short_description = 'Note'
    
    def commentaire_court(self, obj):
        if obj.commentaire:
            return obj.commentaire[:50] + '...' if len(obj.commentaire) > 50 else obj.commentaire
        return '-'
    commentaire_court.short_description = 'Commentaire'
    
    def valider_avis(self, request, queryset):
        queryset.update(est_verifie=True, est_visible=True)
    valider_avis.short_description = "Valider les avis"
    
    def masquer_avis(self, request, queryset):
        queryset.update(est_visible=False)
    masquer_avis.short_description = "Masquer les avis"


# ====================================================================
# ADMIN: HistoriqueRecommandation
# ====================================================================
@admin.register(HistoriqueRecommandation)
class HistoriqueRecommandationAdmin(admin.ModelAdmin):
    """Administration de l'historique des recommandations"""
    list_display = [
        'client', 'produit', 'source_recommandation', 'score_recommandation',
        'statut_display', 'date_recommandation'
    ]
    list_filter = [
        'source_recommandation', 'a_ete_clique', 'a_ete_achete', 'date_recommandation'
    ]
    search_fields = ['client__username', 'produit__nom_produit']
    date_hierarchy = 'date_recommandation'
    readonly_fields = ['date_recommandation', 'date_clic', 'date_achat']
    
    fieldsets = (
        ('Recommandation', {
            'fields': ('client', 'produit', 'source_recommandation', 'score_recommandation')
        }),
        ('Suivi', {
            'fields': ('a_ete_clique', 'date_clic', 'a_ete_achete', 'date_achat')
        }),
        ('Date', {
            'fields': ('date_recommandation',)
        }),
    )
    
    def statut_display(self, obj):
        """Affiche le statut de la recommandation"""
        if obj.a_ete_achete:
            return format_html('<span style="color: green;">✓ Acheté</span>')
        elif obj.a_ete_clique:
            return format_html('<span style="color: orange;">👁 Cliqué</span>')
        return format_html('<span style="color: gray;">- Proposé</span>')
    statut_display.short_description = 'Statut'