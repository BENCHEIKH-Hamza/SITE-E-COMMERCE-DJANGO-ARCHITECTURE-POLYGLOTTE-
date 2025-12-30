from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import RegisterForm
from .models import Produit, Categorie


def get_cart_count(request):
    """Retourne le nombre total d'articles dans le panier."""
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
    """Ajoute un produit au panier stockÃ© en session."""
    if request.method == "POST":
        product_id = str(request.POST.get("product_id"))
        quantity = int(request.POST.get("quantity", 1))

        cart = request.session.get("cart", {})
        if product_id:
            cart[product_id] = cart.get(product_id, 0) + quantity
            request.session["cart"] = cart
        return redirect("cart")

    return redirect("home")


def cart_view(request):
    """Affiche le panier courant avec tous les produits sélectionnés."""
    cart = request.session.get("cart", {})
    items = []
    total = 0.0
    total_quantity = 0

    for product_id, quantity in cart.items():
        product = Produit.objects.filter(pk=product_id).first()
        if not product:
            continue

        subtotal = float(product.prix) * quantity
        total += subtotal
        total_quantity += quantity
        items.append({"product": product, "quantity": quantity, "subtotal": subtotal})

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
    
    cart = request.session.get("cart", {})
    if not cart:
        return redirect("cart")

    if request.method == "POST":
        request.session["cart"] = {}
        return redirect("order_success")

    total = 0.0
    for product_id, quantity in cart.items():
        product = Produit.objects.filter(pk=product_id).first()
        if product:
            total += float(product.prix) * quantity

    cart_count = get_cart_count(request)
    return render(request, "shop/checkout.html", {
        "total": total,
        "cart_count": cart_count,
    })


def contact_view(request):
    """Page de contact statique."""
    return render(request, "shop/contact.html")


def order_success_view(request):
    """Page de confirmation aprÃ¨s commande."""
    return render(request, "shop/order_success.html")
