"""
Service Neo4j pour gérer les recommandations basées sur les graphes
"""
from neo4j import GraphDatabase
from django.conf import settings
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class Neo4jService:
    """Service pour gérer les opérations Neo4j liées aux recommandations"""
    
    _driver = None
    
    @classmethod
    def _db_name(cls):
        # DB Neo4j Desktop (multi-db)
        return getattr(settings, "NEO4J_SETTINGS", {}).get("database", "neo4j")

    @classmethod
    def get_driver(cls):
        """Obtient une instance du driver Neo4j (singleton)"""
        if cls._driver is None:
            try:
                neo4j_settings = settings.NEO4J_SETTINGS
                cls._driver = GraphDatabase.driver(
                    neo4j_settings['uri'],
                    auth=(neo4j_settings['user'], neo4j_settings['password'])
                )

                # ✅ test de connectivité (plus propre que RETURN 1)
                cls._driver.verify_connectivity()

                logger.info("Connexion Neo4j réussie")
            except Exception as e:
                logger.error(f"Erreur de connexion Neo4j: {e}")
                raise
        return cls._driver

    @classmethod
    def close_driver(cls):
        """Ferme la connexion Neo4j"""
        if cls._driver:
            cls._driver.close()
            cls._driver = None

    @classmethod
    def create_client_node(cls, client_id, client_name, client_email):
        driver = cls.get_driver()
        query = """
        MERGE (c:Client {id: $client_id})
        SET c.name = $client_name,
            c.email = $client_email,
            c.updated_at = datetime()
        RETURN c
        """
        try:
            with driver.session(database=cls._db_name()) as session:
                session.run(query, client_id=client_id, client_name=client_name, client_email=client_email)
                logger.info(f"Client {client_id} créé/mis à jour dans Neo4j")
                return True
        except Exception as e:
            logger.error(f"Erreur lors de la création du client: {e}")
            return False

    @classmethod
    def create_product_node(cls, product_id, product_name, category_id=None, category_name=None):
        driver = cls.get_driver()
        query = """
        MERGE (p:Produit {id: $product_id})
        SET p.name = $product_name,
            p.updated_at = datetime()
        """
        if category_id:
            query += """
            WITH p
            MERGE (cat:Categorie {id: $category_id})
            SET cat.name = $category_name
            MERGE (p)-[:APPARTIENT_A]->(cat)
            """
        query += " RETURN p"

        try:
            with driver.session(database=cls._db_name()) as session:
                params = {'product_id': product_id, 'product_name': product_name}
                if category_id:
                    params['category_id'] = category_id
                    params['category_name'] = category_name or ''
                session.run(query, **params)
                logger.info(f"Produit {product_id} créé/mis à jour dans Neo4j")
                return True
        except Exception as e:
            logger.error(f"Erreur lors de la création du produit: {e}")
            return False

    @classmethod
    def record_purchase(cls, client_id, product_id, order_date=None):
        driver = cls.get_driver()
        query = """
        MATCH (c:Client {id: $client_id}), (p:Produit {id: $product_id})
        MERGE (c)-[r:A_ACHETE]->(p)
        ON CREATE SET r.first_purchase = coalesce($order_date, datetime()),
                     r.purchase_count = 1,
                     r.last_purchase = coalesce($order_date, datetime())
        ON MATCH SET r.purchase_count = r.purchase_count + 1,
                    r.last_purchase = coalesce($order_date, datetime())
        RETURN r
        """
        try:
            with driver.session(database=cls._db_name()) as session:
                session.run(
                    query,
                    client_id=client_id,
                    product_id=product_id,
                    order_date=order_date or datetime.now()
                )
                logger.info(f"Achat enregistré: Client {client_id} → Produit {product_id}")
                return True
        except Exception as e:
            logger.error(f"Erreur lors de l'enregistrement de l'achat: {e}")
            return False

    @classmethod
    def record_view(cls, client_id, product_id):
        driver = cls.get_driver()
        query = """
        MATCH (c:Client {id: $client_id}), (p:Produit {id: $product_id})
        MERGE (c)-[r:A_VU]->(p)
        ON CREATE SET r.view_count = 1, r.last_view = datetime()
        ON MATCH SET r.view_count = r.view_count + 1, r.last_view = datetime()
        RETURN r
        """
        try:
            with driver.session(database=cls._db_name()) as session:
                session.run(query, client_id=client_id, product_id=product_id)
                return True
        except Exception as e:
            logger.error(f"Erreur lors de l'enregistrement de la vue: {e}")
            return False

    @classmethod
    def get_recommendations(cls, client_id, limit=10):
        driver = cls.get_driver()
        query = """
        MATCH (me:Client {id: $client_id})-[:A_ACHETE]->(p1:Produit)<-[:A_ACHETE]-(other:Client)-[:A_ACHETE]->(p2:Produit)
        WHERE NOT (me)-[:A_ACHETE]->(p2)
        WITH p2, count(DISTINCT other) as common_purchases
        ORDER BY common_purchases DESC
        LIMIT $limit
        RETURN p2.id as product_id, common_purchases as score, 'collaborative' as source

        UNION

        MATCH (me:Client {id: $client_id})-[:A_ACHETE]->(p1:Produit)-[:APPARTIENT_A]->(cat:Categorie)<-[:APPARTIENT_A]-(p2:Produit)
        WHERE NOT (me)-[:A_ACHETE]->(p2)
        WITH p2, count(p1) as category_score
        ORDER BY category_score DESC
        LIMIT $limit
        RETURN p2.id as product_id, category_score as score, 'category' as source
        """
        try:
            with driver.session(database=cls._db_name()) as session:
                result = session.run(query, client_id=client_id, limit=limit)
                recommendations = []
                seen_products = set()

                for record in result:
                    product_id = record['product_id']
                    if product_id not in seen_products:
                        recommendations.append({
                            'product_id': product_id,
                            'score': record['score'],
                            'source': record['source']
                        })
                        seen_products.add(product_id)

                recommendations.sort(key=lambda x: x['score'], reverse=True)
                return recommendations[:limit]
        except Exception as e:
            logger.error(f"Erreur lors de la génération de recommandations: {e}")
            return []

    @classmethod
    def get_similar_products(cls, product_id, limit=5):
        driver = cls.get_driver()
        query = """
        MATCH (p1:Produit {id: $product_id})<-[:A_ACHETE]-(c:Client)-[:A_ACHETE]->(p2:Produit)
        WHERE p1 <> p2
        WITH p2, count(c) as similarity_score
        ORDER BY similarity_score DESC
        LIMIT $limit
        RETURN p2.id as product_id, similarity_score
        """
        try:
            with driver.session(database=cls._db_name()) as session:
                result = session.run(query, product_id=product_id, limit=limit)
                return [record['product_id'] for record in result]
        except Exception as e:
            logger.error(f"Erreur lors de la recherche de produits similaires: {e}")
            return []

    @classmethod
    def record_recommendation_view(cls, client_id, product_id, recommendation_source):
        driver = cls.get_driver()
        query = """
        MATCH (c:Client {id: $client_id}), (p:Produit {id: $product_id})
        MERGE (c)-[r:RECOMMANDE]->(p)
        SET r.source = $source,
            r.viewed = true,
            r.viewed_at = datetime()
        RETURN r
        """
        try:
            with driver.session(database=cls._db_name()) as session:
                session.run(
                    query,
                    client_id=client_id,
                    product_id=product_id,
                    source=recommendation_source
                )
                return True
        except Exception as e:
            logger.error(f"Erreur lors de l'enregistrement de la vue de recommandation: {e}")
            return False

    @classmethod
    def clear_all_data(cls):
        driver = cls.get_driver()
        query = "MATCH (n) DETACH DELETE n"
        try:
            with driver.session(database=cls._db_name()) as session:
                session.run(query)
                logger.warning("Toutes les données Neo4j ont été supprimées")
                return True
        except Exception as e:
            logger.error(f"Erreur lors de la suppression: {e}")
            return False
    @classmethod
    def get_session(cls):
        neo4j_settings = settings.NEO4J_SETTINGS
        db = neo4j_settings.get("database", "neo4j")
        return cls.get_driver().session(database=db)