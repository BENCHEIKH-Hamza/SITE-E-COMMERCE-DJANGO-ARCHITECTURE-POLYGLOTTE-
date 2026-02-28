from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.contrib import messages
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

from .forms import RegisterForm
from .models import Produit, Categorie, AdresseClient
from .mongodb_service import MongoDBService
from .neo4j_service import Neo4jService
from .redis_service import RedisService


def get_cart_count(request):
    """Retourne le nombre total d'articles dans le panier."""
    if request.user.is_authenticated:
        # Utiliser Redis pour les utilisateurs connectés
        return RedisService.get_cart_count(request.user.id)
    else:
        # Fallback sur session pour les utilisateurs non connectés
        cart = request.session.get("cart", {})
        return sum(cart.values())


def home(request):
    """Liste des produits disponibles avec filtrage par catégorie."""
    categorie_id = request.GET.get("categorie")
    produits = Produit.objects.filter(est_disponible=True)
    
    if categorie_id:
        produits = produits.filter(categorie_id=categorie_id)
    
    categories = Categorie.objects.filter(est_active=True)
    cart_count = get_cart_count(request)
    
    return render(request, "shop/home.html", {
        "products": produits,
        "categories": categories,
        "selected_categorie": int(categorie_id) if categorie_id else None,
        "cart_count": cart_count,
    })


def product_detail_view(request, product_id):
    """Détail complet d'un produit."""
    product = get_object_or_404(Produit, pk=product_id)
    cart_count = get_cart_count(request)
    return render(request, "shop/product_detail.html", {
        "product": product,
        "cart_count": cart_count,
    })


def register(request):
    """Inscription d'un client. Les infos sont insérées dans la table client."""
    error_message = None
    success_message = None
    
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            try:
                # Sauvegarder le client dans la table client (MySQL)
                user = form.save()
                # S'assurer que les champs sont bien définis
                user.is_active = True
                user.save()
                success_message = f"Compte créé avec succès ! Vous pouvez maintenant vous connecter."
                # Réinitialiser le formulaire après succès
                form = RegisterForm()
            except Exception as e:
                error_message = f"Erreur lors de la création du compte : {str(e)}"
        else:
            error_message = "Veuillez corriger les erreurs ci-dessous."
    else:
        form = RegisterForm()

    return render(request, "shop/register.html", {
        "form": form,
        "error_message": error_message,
        "success_message": success_message,
    })


def login_view(request):
    """Connexion par email. Redirige vers checkout si l'utilisateur venait de là."""
    error = None

    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        user = authenticate(request, username=email, password=password)
        if user:
            login(request, user)
            # Mettre à jour la date de dernière connexion
            user.date_derniere_connexion = timezone.now()
            user.save(update_fields=['date_derniere_connexion'])
            # Rediriger vers checkout si l'utilisateur venait de là
            next_url = request.session.pop('next_url', None)
            if next_url == 'checkout':
                return redirect("checkout")
            return redirect("home")
        else:
            error = "Email ou mot de passe incorrect"

    return render(request, "shop/login.html", {"error": error})


def logout_view(request):
    """DÃ©connexion du client."""
    logout(request)
    return redirect("login")


@login_required
def profil(request):
    """Profil du client connectÃ©."""
    return render(request, "shop/profil.html", {"client": request.user})


def add_to_cart_view(request):
    """Ajoute un produit au panier stocké dans Redis (ou session pour non connectés)."""
    if request.method == "POST":
        product_id = request.POST.get("product_id")
        quantity = int(request.POST.get("quantity", 1))

        if not product_id:
            return redirect("home")

        if request.user.is_authenticated:
            # Utiliser Redis pour les utilisateurs connectés
            RedisService.add_to_cart(request.user.id, product_id, quantity)
        else:
            # Fallback sur session pour les utilisateurs non connectés
            cart = request.session.get("cart", {})
            product_id_str = str(product_id)
            cart[product_id_str] = cart.get(product_id_str, 0) + quantity
            request.session["cart"] = cart
        
        return redirect("cart")

    return redirect("home")


def cart_view(request):
    """Affiche le panier courant avec tous les produits sélectionnés."""
    # Récupérer le panier depuis Redis (ou session)
    if request.user.is_authenticated:
        cart = RedisService.get_cart(request.user.id)
    else:
        cart = request.session.get("cart", {})
    
    items = []
    total = 0.0
    total_quantity = 0

    for product_id, quantity in cart.items():
        try:
            product = Produit.objects.filter(pk=int(product_id)).first()
            if not product:
                continue

            subtotal = float(product.prix) * quantity
            total += subtotal
            total_quantity += quantity
            items.append({"product": product, "quantity": quantity, "subtotal": subtotal})
        except (ValueError, TypeError):
            continue

    cart_count = get_cart_count(request)
    return render(request, "shop/cart.html", {
        "items": items,
        "total": total,
        "total_quantity": total_quantity,
        "cart_count": cart_count,
    })


def checkout_view(request):
    """Écran de paiement avec formulaire. Redirige vers login si non connecté."""
    # Vérifier si l'utilisateur est connecté
    if not request.user.is_authenticated:
        # Sauvegarder l'URL de retour pour après le login
        request.session['next_url'] = 'checkout'
        return redirect("login")
    
    # Récupérer le panier depuis Redis
    cart = RedisService.get_cart(request.user.id)
    if not cart:
        return redirect("cart")

    if request.method == "POST":
        try:
            # Récupérer l'adresse du formulaire ou depuis la base de données
            adresse = AdresseClient.objects.filter(
                client=request.user, 
                est_principale=True
            ).first()
            
            if not adresse:
                # Si pas d'adresse principale, prendre la première adresse
                adresse = AdresseClient.objects.filter(client=request.user).first()
            
            # Utiliser les données du formulaire si disponibles, sinon utiliser l'adresse de la DB
            adresse_data = {
                'rue': request.POST.get('rue', '') or (adresse.rue if adresse else ''),
                'ville': request.POST.get('ville', '') or (adresse.ville if adresse else ''),
                'code_postal': request.POST.get('code_postal', '') or (adresse.code_postal if adresse else ''),
                'pays': request.POST.get('pays', 'Maroc') or (adresse.pays if adresse else 'Maroc'),
            }
            
            # Valider que l'adresse est complète
            if not all([adresse_data['rue'], adresse_data['ville'], adresse_data['code_postal']]):
                messages.error(request, "Veuillez remplir tous les champs d'adresse.")
                return redirect("checkout")
            
            # Préparer les données de la commande pour MongoDB
            items = []
            total = Decimal('0.00')
            
            for product_id_str, quantity in cart.items():
                try:
                    product_id = int(product_id_str)
                    product = Produit.objects.filter(pk=product_id).first()
                    if product:
                        item_total = Decimal(str(product.prix)) * Decimal(str(quantity))
                        total += item_total
                        
                        # Préparer l'item avec toutes les informations nécessaires
                        items.append({
                            'produit_id': product.id,
                            'produit_nom': product.nom_produit,
                            'quantite': quantity,
                            'prix_unitaire': float(product.prix),
                            'sous_total': float(item_total)
                        })
                except (ValueError, TypeError):
                    continue
            
            # Préparer les données de la commande
            order_data = {
                'client_id': request.user.id,
                'client_email': request.user.email,
                'client_name': f"{request.user.first_name} {request.user.last_name}".strip(),
                'adresse': adresse_data,
                'items': items,
                'montant_total': float(total),
                'frais_livraison': float(request.POST.get('frais_livraison', 0.0)),
                'etat': 'En attente',
                'paiement': {
                    'methode': request.POST.get('methode_paiement', 'Carte bancaire'),
                    'statut': 'En attente',
                    'date_paiement': timezone.now().isoformat(),
                }
            }
            
            # Créer la commande dans MongoDB
            order_id = MongoDBService.create_order(order_data)
            
            # Enregistrer les achats dans Neo4j pour les recommandations
            try:
                # S'assurer que le client existe dans Neo4j
                Neo4jService.create_client_node(
                    client_id=request.user.id,
                    client_name=f"{request.user.first_name} {request.user.last_name}".strip(),
                    client_email=request.user.email
                )
                
                # Enregistrer chaque achat dans Neo4j
                for item in items:
                    # S'assurer que le produit existe dans Neo4j
                    product = Produit.objects.get(pk=item['produit_id'])
                    Neo4jService.create_product_node(
                        product_id=product.id,
                        product_name=product.nom_produit,
                        category_id=product.categorie.id if product.categorie else None,
                        category_name=product.categorie.nom_categorie if product.categorie else None
                    )
                    # Enregistrer l'achat
                    Neo4jService.record_purchase(
                        client_id=request.user.id,
                        product_id=item['produit_id']
                    )
            except Exception as e:
                # Ne pas bloquer la création de commande si Neo4j échoue
                logger.error(f"Erreur lors de l'enregistrement Neo4j: {e}")
            
            # Vider le panier après création de la commande (dans Redis)
            RedisService.clear_cart(request.user.id)
            
            # Stocker l'ID de commande dans la session pour la page de succès
            request.session['last_order_id'] = str(order_id)
            
            messages.success(request, f"Votre commande #{str(order_id)[:8]} a été créée avec succès!")
            return redirect("order_success")
            
        except Exception as e:
            messages.error(request, f"Erreur lors de la création de la commande: {str(e)}")
            # Ne pas vider le panier en cas d'erreur
            return redirect("checkout")

    # GET request - Afficher le formulaire
    total = Decimal('0.00')
    cart_items = []
    
    for product_id_str, quantity in cart.items():
        try:
            product_id = int(product_id_str)
            product = Produit.objects.filter(pk=product_id).first()
            if product:
                item_total = Decimal(str(product.prix)) * Decimal(str(quantity))
                total += item_total
                cart_items.append({
                    'product': product,
                    'quantity': quantity,
                    'subtotal': float(item_total)
                })
        except (ValueError, TypeError):
            continue

    cart_count = get_cart_count(request)
    
    # Récupérer l'adresse du client pour pré-remplir le formulaire
    adresse = AdresseClient.objects.filter(
        client=request.user, 
        est_principale=True
    ).first()
    
    return render(request, "shop/checkout.html", {
        "total": float(total),
        "cart_count": cart_count,
        "cart_items": cart_items,
        "adresse": adresse,
    })


def contact_view(request):
    """Page de contact statique."""
    return render(request, "shop/contact.html")


def order_success_view(request):
    """Page de confirmation après commande."""
    order_id = request.session.get('last_order_id')
    order = None
    if order_id:
        order = MongoDBService.get_order_by_id(order_id)
        if order:
            order = MongoDBService.format_order_for_display(order)
    
    return render(request, "shop/order_success.html", {
        'order': order,
        'order_id': order_id,
    })


@login_required
def mes_commandes_view(request):
    """Affiche toutes les commandes du client connecté depuis MongoDB"""
    orders = MongoDBService.get_orders_by_client(request.user.id)
    
    # Formater les commandes pour l'affichage
    formatted_orders = []
    for order in orders:
        formatted_order = MongoDBService.format_order_for_display(order)
        if formatted_order:
            formatted_orders.append(formatted_order)
    
    cart_count = get_cart_count(request)
    
    return render(request, "shop/commandes.html", {
        'orders': formatted_orders,
        'cart_count': cart_count,
    })


@login_required
def recommendations_view(request):
    """
    Affiche les produits recommandés pour le client connecté.
    - Récupère les IDs depuis Neo4j
    - Récupère les objets Produit depuis la DB Django
    """
    cart_count = get_cart_count(request)

    try:
        recs = Neo4jService.get_recommendations(client_id=request.user.id, limit=12)
        # recs = [{"product_id": 1, "score": X, "source": "collaborative"}, ...]

        product_ids = [r["product_id"] for r in recs]
        products = list(Produit.objects.filter(id__in=product_ids, est_disponible=True))

        # Map id -> Produit pour garder l'ordre Neo4j
        prod_map = {p.id: p for p in products}

        recommended_products = []
        for r in recs:
            p = prod_map.get(r["product_id"])
            if p:
                recommended_products.append({
                    "product": p,
                    "score": r.get("score", 0),
                    "source": r.get("source", ""),
                })

        # Fallback si Neo4j ne renvoie rien (nouveau client)
        if not recommended_products:
            fallback_products = Produit.objects.filter(est_disponible=True).order_by("-date_ajout")[:12]
            recommended_products = [{"product": p, "score": None, "source": "fallback"} for p in fallback_products]
            messages.info(request, "Pas assez d'historique d'achats. Voici des produits récents en attendant 🙂")

        return render(request, "shop/recommendations.html", {
            "recommended_products": recommended_products,
            "cart_count": cart_count,
        })

    except Exception as e:
        logger.error(f"Erreur recommendations_view: {e}")
        messages.error(request, "Erreur Neo4j. Impossible de charger les recommandations.")
        return redirect("home")

