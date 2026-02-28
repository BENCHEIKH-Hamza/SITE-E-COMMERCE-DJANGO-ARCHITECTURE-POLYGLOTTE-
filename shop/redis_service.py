"""
Service Redis pour gérer le panier
"""
import redis
import json
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class RedisService:
    """Service pour gérer les opérations Redis liées au panier"""
    
    _client = None
    
    @classmethod
    def get_client(cls):
        """Obtient une instance du client Redis (singleton)"""
        if cls._client is None:
            try:
                redis_settings = settings.REDIS_SETTINGS
                cls._client = redis.Redis(
                    host=redis_settings.get('host', 'localhost'),
                    port=redis_settings.get('port', 6379),
                    db=redis_settings.get('db', 0),
                    decode_responses=redis_settings.get('decode_responses', True),
                    socket_connect_timeout=5
                )
                # Test de connexion
                cls._client.ping()
                logger.info("Connexion Redis réussie")
            except Exception as e:
                logger.error(f"Erreur de connexion Redis: {e}")
                raise
        return cls._client
    
    @classmethod
    def get_cart_key(cls, user_id):
        """Génère la clé Redis pour le panier d'un utilisateur"""
        return f"cart:user:{user_id}"
    
    @classmethod
    def get_cart(cls, user_id):
        """
        Récupère le panier d'un utilisateur depuis Redis
        
        Args:
            user_id: ID de l'utilisateur
        
        Returns:
            dict: Dictionnaire {product_id: quantity}
        """
        try:
            client = cls.get_client()
            key = cls.get_cart_key(user_id)
            cart_data = client.get(key)
            
            if cart_data:
                return json.loads(cart_data)
            return {}
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du panier: {e}")
            return {}
    
    @classmethod
    def set_cart(cls, user_id, cart):
        """
        Sauvegarde le panier d'un utilisateur dans Redis
        
        Args:
            user_id: ID de l'utilisateur
            cart: Dictionnaire {product_id: quantity}
        
        Returns:
            bool: True si succès
        """
        try:
            client = cls.get_client()
            key = cls.get_cart_key(user_id)
            
            if cart:
                # Sauvegarder avec expiration de 30 jours (optionnel)
                client.setex(key, 30 * 24 * 60 * 60, json.dumps(cart))
            else:
                # Supprimer si panier vide
                client.delete(key)
            
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde du panier: {e}")
            return False
    
    @classmethod
    def add_to_cart(cls, user_id, product_id, quantity=1):
        """
        Ajoute un produit au panier
        
        Args:
            user_id: ID de l'utilisateur
            product_id: ID du produit
            quantity: Quantité à ajouter
        
        Returns:
            bool: True si succès
        """
        try:
            cart = cls.get_cart(user_id)
            product_id_str = str(product_id)
            
            current_quantity = cart.get(product_id_str, 0)
            cart[product_id_str] = current_quantity + quantity
            
            return cls.set_cart(user_id, cart)
        except Exception as e:
            logger.error(f"Erreur lors de l'ajout au panier: {e}")
            return False
    
    @classmethod
    def remove_from_cart(cls, user_id, product_id):
        """
        Retire un produit du panier
        
        Args:
            user_id: ID de l'utilisateur
            product_id: ID du produit
        
        Returns:
            bool: True si succès
        """
        try:
            cart = cls.get_cart(user_id)
            product_id_str = str(product_id)
            
            if product_id_str in cart:
                del cart[product_id_str]
                return cls.set_cart(user_id, cart)
            
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la suppression du panier: {e}")
            return False
    
    @classmethod
    def update_cart_item(cls, user_id, product_id, quantity):
        """
        Met à jour la quantité d'un produit dans le panier
        
        Args:
            user_id: ID de l'utilisateur
            product_id: ID du produit
            quantity: Nouvelle quantité (0 pour supprimer)
        
        Returns:
            bool: True si succès
        """
        try:
            if quantity <= 0:
                return cls.remove_from_cart(user_id, product_id)
            
            cart = cls.get_cart(user_id)
            cart[str(product_id)] = quantity
            
            return cls.set_cart(user_id, cart)
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour du panier: {e}")
            return False
    
    @classmethod
    def clear_cart(cls, user_id):
        """
        Vide le panier d'un utilisateur
        
        Args:
            user_id: ID de l'utilisateur
        
        Returns:
            bool: True si succès
        """
        try:
            client = cls.get_client()
            key = cls.get_cart_key(user_id)
            client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la vidange du panier: {e}")
            return False
    
    @classmethod
    def get_cart_count(cls, user_id):
        """
        Retourne le nombre total d'articles dans le panier
        
        Args:
            user_id: ID de l'utilisateur
        
        Returns:
            int: Nombre total d'articles
        """
        try:
            cart = cls.get_cart(user_id)
            return sum(cart.values())
        except Exception as e:
            logger.error(f"Erreur lors du comptage du panier: {e}")
            return 0
    
    @classmethod
    def get_cart_items_count(cls, user_id):
        """
        Retourne le nombre de produits différents dans le panier
        
        Args:
            user_id: ID de l'utilisateur
        
        Returns:
            int: Nombre de produits différents
        """
        try:
            cart = cls.get_cart(user_id)
            return len(cart)
        except Exception as e:
            logger.error(f"Erreur lors du comptage des items: {e}")
            return 0

