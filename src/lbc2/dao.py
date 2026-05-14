"""
Module DAO (Data Access Object) pour la gestion des annonces automobiles en base SQLite.

Ce module implémente le pattern DAO pour isoler la logique d'accès aux données
de la logique métier. Il fournit une interface CRUD pour la table 'cars'.
"""

# --- Imports ---
import sqlite3
from datetime import datetime
from contextlib import contextmanager
from dataclasses import dataclass


@dataclass
class CarRecord:
    """Représente un enregistrement d'annonce dans la base de données."""

    marque: str | None
    modele: str | None
    titre: str
    prix: int
    ancien_prix: int | None
    kilometrage: int | None
    boite_vitesses: str | None
    annee: int | None
    date_de_publication: str | None
    url: str
    update_date: str | None = None
    duration_on_site: int | None = None
    price_variation: float | None = None


class CarDAO:
    """Data Access Object pour la table 'cars' dans la base SQLite.

    Implémente le pattern DAO en fournissant une abstraction complète
    des opérations CRUD sur les annonces automobiles.

    Attributes:
        db_path: Chemin vers le fichier de base de données SQLite.
    """

    _CREATE_TABLE_SQL: str = """
        CREATE TABLE IF NOT EXISTS cars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            marque TEXT,
            modele TEXT,
            titre TEXT NOT NULL,
            prix INTEGER NOT NULL,
            ancien_prix INTEGER,
            kilometrage INTEGER,
            boite_vitesses TEXT,
            annee INTEGER,
            date_de_publication TEXT,
            url TEXT NOT NULL,
            update_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            duration_on_site INTEGER,
            price_variation REAL
        );
    """

    _INSERT_SQL: str = """
        INSERT INTO cars (
            marque, modele, titre, prix, ancien_prix,
            kilometrage, boite_vitesses, annee,
            date_de_publication, url, update_date,
            duration_on_site, price_variation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """

    _GET_STATS_SQL: str = """
        SELECT marque, modele, annee, boite_vitesses,
               round(AVG(prix)) AS moyenne_prix,
               round(AVG(kilometrage)) as moyenne_km
        FROM cars
        WHERE update_date = (SELECT max(update_date) FROM cars)
        GROUP BY marque, modele, annee, boite_vitesses;
    """

    def __init__(self, db_path: str) -> None:
        """Initialise le DAO et crée la base/table si nécessaire.

        Args:
            db_path: Chemin vers le fichier SQLite.
        """
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """Crée la base de données et la table 'cars' si elles n'existent pas."""
        with self._get_connection() as conn:
            conn.execute(self._CREATE_TABLE_SQL)
            conn.commit()

    @contextmanager
    def _get_connection(self) -> sqlite3.Connection:
        """Factory de connexion SQLite avec gestion automatique du contexte.

        Yields:
            Une connexion SQLite configurée avec le row_factory.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        try:
            yield conn
        finally:
            conn.close()

    @staticmethod
    def _compute_derived_fields(record: "CarRecord", update_date: str) -> None:
        """Calcule et assigne les champs dérivés sur un enregistrement.

        - duration_on_site : différence en jours entre update_date et date_de_publication
        - price_variation  : variation en % entre prix et ancien_prix

        Args:
            record: L'enregistrement à enrichir.
            update_date: La date de scan au format YYYY-MM-DD.
        """
        # duration_on_site
        if record.date_de_publication:
            try:
                pub_date = datetime.fromisoformat(record.date_de_publication)
                upd_date = datetime.strptime(update_date, "%Y-%m-%d")
                record.duration_on_site = (upd_date - pub_date).days
            except (ValueError, TypeError):
                record.duration_on_site = None

        # price_variation
        if record.ancien_prix is not None and record.ancien_prix > 0:
            record.price_variation = round((record.prix - record.ancien_prix) / record.ancien_prix * 100, 2)

    def insert(self, record: CarRecord) -> int:
        """Insère un nouvel enregistrement dans la table 'cars'.

        Chaque appel crée une nouvelle ligne, permettant d'historiser
        les mêmes annonces lors d'exécutions successives du script.

        Les champs dérivés (duration_on_site, price_variation) sont
        calculés automatiquement si les données sources sont présentes.

        Args:
            record: L'objet CarRecord à insérer.

        Returns:
            L'ID de la ligne insérée.
        """
        update_date = record.update_date or datetime.now().strftime("%Y-%m-%d")
        self._compute_derived_fields(record, update_date)
        with self._get_connection() as conn:
            cursor = conn.execute(
                self._INSERT_SQL,
                (
                    record.marque,
                    record.modele,
                    record.titre,
                    record.prix,
                    record.ancien_prix,
                    record.kilometrage,
                    record.boite_vitesses,
                    record.annee,
                    record.date_de_publication,
                    record.url,
                    update_date,
                    record.duration_on_site,
                    record.price_variation,
                ),
            )
            conn.commit()
            return cursor.lastrowid

    def insert_many(self, records: list[CarRecord]) -> int:
        """Insère un lot d'enregistrements en une seule transaction.

        Chaque exécution du script ajoute de nouvelles lignes,
        permettant de suivre l'historique des annonces jour après jour.

        Les champs dérivés (duration_on_site, price_variation) sont
        calculés automatiquement si les données sources sont présentes.

        Args:
            records: Liste des objets CarRecord à insérer.

        Returns:
            Le nombre d'enregistrements insérés.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        with self._get_connection() as conn:
            params = []
            for r in records:
                self._compute_derived_fields(r, today)
                params.append((
                    r.marque,
                    r.modele,
                    r.titre,
                    r.prix,
                    r.ancien_prix,
                    r.kilometrage,
                    r.boite_vitesses,
                    r.annee,
                    r.date_de_publication,
                    r.url,
                    today,
                    r.duration_on_site,
                    r.price_variation,
                ))
            conn.executemany(self._INSERT_SQL, params)
            conn.commit()
        return len(records)

    def get_all(self) -> list[CarRecord]:
        """Récupère tous les enregistrements de la table 'cars'.

        Returns:
            Liste de tous les objets CarRecord.
        """
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM cars ORDER BY prix ASC;")
            return [
                CarRecord(
                    marque=row["marque"],
                    modele=row["modele"],
                    titre=row["titre"],
                    prix=row["prix"],
                    ancien_prix=row["ancien_prix"],
                    kilometrage=row["kilometrage"],
                    boite_vitesses=row["boite_vitesses"],
                    annee=row["annee"],
                    date_de_publication=row["date_de_publication"],
                    url=row["url"],
                    update_date=row["update_date"],
                    duration_on_site=row["duration_on_site"],
                    price_variation=row["price_variation"],
                )
                for row in cursor.fetchall()
            ]

    def get_count(self) -> int:
        """Retourne le nombre total d'annonces en base.

        Returns:
            Le nombre de lignes dans la table 'cars'.
        """
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM cars;")
            return cursor.fetchone()[0]

    def get_stats(self) -> list[dict[str, object]]:
        """Récupère les statistiques agrégées du dernier scan.

        Retourne les moyennes de prix et kilométrage groupées par
        marque, modèle, année et boîte de vitesses, pour la date
        de scan la plus récente en base.

        Returns:
            Liste de dictionnaires, un par groupe statistique.
        """
        with self._get_connection() as conn:
            cursor = conn.execute(self._GET_STATS_SQL)
            return [dict(row) for row in cursor.fetchall()]
