"""
Service MongoDB pour gérer les commandes en NoSQL
"""
from pymongo import MongoClient
from django.conf import settings
from datetime import datetime
from bson import ObjectId
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


class MongoDBService:
    """Service pour gérer les opérations MongoDB liées aux commandes"""
    
    _client = None
    _db = None
    
    @classmethod
    def get_client(cls):
        """Obtient une instance du client MongoDB (singleton)"""
        if cls._client is None:
            try:
                mongodb_settings = settings.MONGODB_SETTINGS
                cls._client = MongoClient(
                    host=mongodb_settings.get('host', 'localhost'),
                    port=mongodb_settings.get('port', 27017),
                    serverSelectionTimeoutMS=5000
                )
                # Test de connexion
                cls._client.server_info()
                logger.info("Connexion MongoDB réussie")
            except Exception as e:
                logger.error(f"Erreur de connexion MongoDB: {e}")
                raise
        return cls._client
    
    @classmethod
    def get_database(cls):
        """Obtient la base de données MongoDB"""
        if cls._db is None:
            client = cls.get_client()
            db_name = settings.MONGODB_SETTINGS.get('db_name', 'nosql_orders')
            cls._db = client[db_name]
        return cls._db
    
    @classmethod
    def get_orders_collection(cls):
        """Obtient la collection des commandes"""
        db = cls.get_database()
        return db['commandes']
    
    @classmethod
    def create_order(cls, order_data):
        """
        Crée une nouvelle commande dans MongoDB
        
        Args:
            order_data: Dictionnaire contenant les données de la commande
                - client_id: ID du client (depuis SQL)
                - client_email: Email du client
                - client_name: Nom complet du client
                - adresse: Dictionnaire avec les informations d'adresse
                - items: Liste des items de la commande
                - montant_total: Montant total
                - frais_livraison: Frais de livraison
                - etat: État initial de la commande
        
        Returns:
            ObjectId: ID de la commande créée
        """
        collection = cls.get_orders_collection()
        
        # Préparer le document de commande
        order_document = {
            'client_id': order_data['client_id'],
            'client_email': order_data.get('client_email', ''),
            'client_name': order_data.get('client_name', ''),
            'adresse': order_data['adresse'],
            'items': order_data['items'],  # Liste des items intégrés dans la commande
            'montant_total': float(order_data['montant_total']),
            'frais_livraison': float(order_data.get('frais_livraison', 0.0)),
            'etat': order_data.get('etat', 'En attente'),
            'date_commande': datetime.now(),
            'date_livraison_estimee': order_data.get('date_livraison_estimee'),
            'date_livraison_reelle': order_data.get('date_livraison_reelle'),
            # Informations de paiement intégrées (optionnel)
            'paiement': order_data.get('paiement'),
        }
        
        # Calculer le montant final
        order_document['montant_final'] = (
            order_document['montant_total'] + order_document['frais_livraison']
        )
        
        try:
            result = collection.insert_one(order_document)
            logger.info(f"Commande créée avec l'ID: {result.inserted_id}")
            return result.inserted_id
        except Exception as e:
            logger.error(f"Erreur lors de la création de la commande: {e}")
            raise
    
    @classmethod
    def get_order_by_id(cls, order_id):
        """
        Récupère une commande par son ID
        
        Args:
            order_id: ObjectId ou string de la commande
        
        Returns:
            dict: Document de la commande ou None
        """
        collection = cls.get_orders_collection()
        
        try:
            if isinstance(order_id, str):
                order_id = ObjectId(order_id)
            order = collection.find_one({'_id': order_id})
            return order
        except Exception as e:
            logger.error(f"Erreur lors de la récupération de la commande: {e}")
            return None
    
    @classmethod
    def get_orders_by_client(cls, client_id):
        """
        Récupère toutes les commandes d'un client
        
        Args:
            client_id: ID du client (depuis SQL)
        
        Returns:
            list: Liste des commandes du client, triées par date décroissante
        """
        collection = cls.get_orders_collection()
        
        try:
            orders = list(collection.find({'client_id': client_id})
                         .sort('date_commande', -1))
            return orders
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des commandes: {e}")
            return []
    
    @classmethod
    def update_order_status(cls, order_id, new_status):
        """
        Met à jour l'état d'une commande
        
        Args:
            order_id: ObjectId ou string de la commande
            new_status: Nouvel état de la commande
        
        Returns:
            bool: True si la mise à jour a réussi
        """
        collection = cls.get_orders_collection()
        
        try:
            if isinstance(order_id, str):
                order_id = ObjectId(order_id)
            
            result = collection.update_one(
                {'_id': order_id},
                {'$set': {'etat': new_status}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour de la commande: {e}")
            return False
    
    @classmethod
    def get_all_orders(cls, limit=None):
        """
        Récupère toutes les commandes
        
        Args:
            limit: Nombre maximum de commandes à retourner (optionnel)
        
        Returns:
            list: Liste des commandes, triées par date décroissante
        """
        collection = cls.get_orders_collection()
        
        try:
            query = collection.find().sort('date_commande', -1)
            if limit:
                query = query.limit(limit)
            return list(query)
        except Exception as e:
            logger.error(f"Erreur lors de la récupération de toutes les commandes: {e}")
            return []
    
    @classmethod
    def format_order_for_display(cls, order_doc):
        """
        Formate un document MongoDB pour l'affichage
        
        Args:
            order_doc: Document MongoDB de la commande
        
        Returns:
            dict: Document formaté avec des champs convertis
        """
        if not order_doc:
            return None
        
        formatted = order_doc.copy()
        # Convertir ObjectId en string et renommer _id en id (Django n'accepte pas _id dans les templates)
        formatted['id'] = str(formatted.pop('_id', ''))
        # Garder date_commande comme datetime pour que Django puisse utiliser le filtre date
        # Django peut utiliser datetime directement dans les templates
        
        return formatted

