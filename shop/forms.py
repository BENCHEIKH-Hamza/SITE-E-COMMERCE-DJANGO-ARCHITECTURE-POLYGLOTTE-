from django.contrib.auth.forms import UserCreationForm
from django import forms
from .models import Client

class RegisterForm(UserCreationForm):
    """
    Formulaire d'inscription basé sur le modèle Client.
    Utilise l'email comme identifiant en recopiant la valeur dans `username`.
    Les données sont insérées dans la table client (MySQL).
    """
    
    email = forms.EmailField(
        required=True,
        label="Email",
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'votre@email.com'})
    )
    first_name = forms.CharField(
        required=True,
        max_length=150,
        label="Prénom",
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Votre prénom'})
    )
    last_name = forms.CharField(
        required=True,
        max_length=150,
        label="Nom",
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Votre nom'})
    )
    telephone = forms.CharField(
        required=False,
        max_length=20,
        label="Téléphone",
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Votre téléphone (optionnel)'})
    )

    class Meta:
        model = Client
        fields = [
            "email",
            "first_name",
            "last_name",
            "telephone",
            "password1",
            "password2",
        ]

    def save(self, commit=True):
        """Sauvegarde le client dans la table client (MySQL)."""
        user = super().save(commit=False)
        # Utiliser l'email comme username pour l'authentification
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data.get("first_name", "")
        user.last_name = self.cleaned_data.get("last_name", "")
        user.telephone = self.cleaned_data.get("telephone", "")
        user.is_active = True
        user.is_staff = False
        user.is_superuser = False
        
        if commit:
            # Sauvegarder dans MySQL (table client)
            user.save()
        return user
