"""
Modèles de données du package lbc2.

Contient les dataclasses représentant les entités métier :
- Annonce : une annonce automobile extraite de leboncoin
"""

# --- Imports ---
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Annonce:
    """Représente une annonce automobile extraite de leboncoin."""

    marque: str
    modele: str
    titre: str
    prix: int
    ancien_prix: int | None
    kilometrage: int | None
    boite_vitesses: str | None
    annee: int | None
    date_de_publication: datetime | None
    url: str


def format_annonce(annonce: Annonce) -> str:
    """Formate une annonce en une chaîne lisible pour l'affichage console.

    Args:
        annonce: L'objet Annonce à formater.

    Returns:
        Une chaîne de caractères formatée.
    """
    km = f"{annonce.kilometrage:,} km" if annonce.kilometrage is not None else "N/A"
    bv = annonce.boite_vitesses or "N/A"
    prix_fmt = f"{annonce.prix:,} €"

    return (
        f"  • {annonce.titre}\n"
        f"      Marque : {annonce.marque}  |  Modèle : {annonce.modele}\n"
        f"      Prix : {prix_fmt}  |  Km : {km}  |  Boîte : {bv} | Année : {annonce.annee or 'N/A'}\n"
        f"      Publié le : {annonce.date_de_publication.strftime('%Y-%m-%d') if annonce.date_de_publication else 'N/A'}\n"
        f"      Ancien prix : {f'{annonce.ancien_prix:,} €' if annonce.ancien_prix is not None else 'N/A'}\n"
        f"      Lien : {annonce.url}"
    )
