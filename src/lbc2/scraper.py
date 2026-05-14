"""
Module de scraping pour leboncoin.fr.

Fournit les fonctions de récupération, parsing et extraction
des annonces depuis les pages de recherche.
"""

# --- Imports ---
import json
import sys
import time

import requests
from bs4 import BeautifulSoup
from datetime import datetime

from lbc2.config import HEADERS, GEARBOX_LABELS
from lbc2.models import Annonce


def _build_url(base_url: str, page: int, ref_id: str | None = None) -> str:
    """Construit l'URL de recherche avec les paramètres de pagination."""
    if page <= 1:
        return base_url
    url = f"{base_url}&page={page}"
    if ref_id:
        url += f"&ref_id={ref_id}"
    return url


def fetch_page(url: str, page: int = 1, ref_id: str | None = None, max_retries: int = 3) -> str:
    """Récupère le contenu HTML de la page leboncoin.

    Args:
        url: L'URL de base de la page de recherche.
        page: Le numéro de page à récupérer (défaut: 1).
        ref_id: L'identifiant de session requis par leboncoin pour la pagination.
        max_retries: Nombre maximal de tentatives en cas d'erreur (défaut: 3).

    Returns:
        Le contenu HTML de la page, ou chaîne vide si toutes les tentatives échouent.
    """
    target_url = _build_url(url, page, ref_id)
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(target_url, headers=HEADERS, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.RequestException as exc:
            if attempt < max_retries:
                wait = 5 * attempt
                print(
                    f"    Erreur page {page} (tentative {attempt}/{max_retries}) : "
                    f"{exc}. Nouvelle tentative dans {wait}s...",
                    file=sys.stderr,
                )
                time.sleep(wait)
            else:
                print(
                    f"    Impossible de récupérer la page {page} "
                    f"après {max_retries} tentatives : {exc}",
                    file=sys.stderr,
                )
    return ""


def extract_ads_from_next_data(html: str) -> tuple[list[dict], int, str | None]:
    """Extrait les annonces depuis le script __NEXT_DATA__ injecté par Next.js.

    Leboncoin utilise Next.js pour le rendu côté serveur. Les données des
    annonces sont sérialisées dans un bloc JSON à l'intérieur d'une balise
    <script id="__NEXT_DATA__">.

    Args:
        html: Le contenu HTML complet de la page.

    Returns:
        Un tuple (annonces, max_pages, ref_id) contenant la liste des dictionnaires
        bruts et le nombre maximum de pages disponibles.
    """
    soup = BeautifulSoup(html, "html.parser")

    script_tag = soup.find("script", id="__NEXT_DATA__")
    if script_tag is None:
        print(
            "Impossible de trouver le script __NEXT_DATA__. "
            "La structure de la page a peut-être changé.",
            file=sys.stderr,
        )
        sys.exit(1)

    next_data = json.loads(script_tag.string)
    page_props = next_data.get("props", {}).get("pageProps", {})
    search_data = page_props.get("searchData", {})

    max_pages = search_data.get("max_pages", 1)
    ref_id = search_data.get("referrer_id")

    return search_data.get("ads", []), max_pages, ref_id


def _get_attribute(attributes: list[dict], key: str) -> str | None:
    """Récupère la valeur d'un attribut spécifique depuis la liste d'attributs.

    Args:
        attributes: Liste des attributs de l'annonce.
        key: La clé de l'attribut recherché (ex: "mileage", "gearbox").

    Returns:
        La valeur brute de l'attribut, ou None s'il est absent.
    """
    for attr in attributes:
        if attr.get("key") == key:
            return attr.get("value")
    return None


def parse_annonce(raw: dict) -> Annonce:
    """Convertit un dictionnaire brut d'annonce en objet Annonce structuré.

    Args:
        raw: Dictionnaire brut issu de la réponse API leboncoin.

    Returns:
        Un objet Annonce avec les champs extraits et normalisés.
    """
    titre = raw.get("subject", "").strip()

    # Le prix est stocké en centimes
    prix_cents = raw.get("price_cents", 0) or 0
    prix = prix_cents // 100

    # URL directe de l'annonce
    url = raw.get("url", "").strip()

    # Date de première publication
    first_publication_date_raw = raw.get("first_publication_date")
    date_de_publication = (
        datetime.fromisoformat(first_publication_date_raw)
        if first_publication_date_raw
        else None
    )

    # Attributs spécifiques au véhicule
    attributes = raw.get("attributes", [])

    mileage_raw = _get_attribute(attributes, "mileage")
    kilometrage = int(mileage_raw) if mileage_raw and mileage_raw.isdigit() else None

    gearbox_raw = _get_attribute(attributes, "gearbox")
    boite_vitesses = GEARBOX_LABELS.get(gearbox_raw) if gearbox_raw else None

    regdate_raw = _get_attribute(attributes, "regdate")
    annee = int(regdate_raw[:4]) if regdate_raw and len(regdate_raw) >= 4 else None

    old_price_raw = _get_attribute(attributes, "old_price")
    ancien_prix = int(old_price_raw) if old_price_raw and old_price_raw.isdigit() else prix

    marque = _get_attribute(attributes, "brand")
    modele = _get_attribute(attributes, "model")

    return Annonce(
        marque=marque,
        modele=modele,
        titre=titre,
        prix=prix,
        annee=annee,
        kilometrage=kilometrage,
        boite_vitesses=boite_vitesses,
        url=url,
        ancien_prix=ancien_prix,
        date_de_publication=date_de_publication,
    )
