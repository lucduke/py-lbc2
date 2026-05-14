#!/usr/bin/env python3

"""
Script d'extraction d'annonces automobiles depuis leboncoin.fr.

Ce script récupère les annonces de Porsche 911 depuis leboncoin en utilisant
BeautifulSoup pour parser le HTML et extraire les données embarquées dans le
script __NEXT_DATA__ (Next.js SSR).

Usage:
    python -m lbc2 --grab-data
    python -m lbc2 --stats
"""

# --- Imports ---
import argparse
import csv
import sys
import time

from lbc2.config import URL, DATABASE_PATH, STATISTICS_FILE
from lbc2.models import format_annonce
from lbc2.scraper import fetch_page, extract_ads_from_next_data, parse_annonce
from lbc2.dao import CarDAO, CarRecord


def _cmd_grab_data() -> None:
    """Scrape leboncoin et sauvegarde les annonces en base."""
    if not URL:
        print("Erreur : URL non définie dans .env", file=sys.stderr)
        sys.exit(1)

    print("Récupération de la page 1...")
    html = fetch_page(url=URL, page=1)
    raw_ads, max_pages, ref_id = extract_ads_from_next_data(html)
    all_raw_ads: list[dict] = list(raw_ads)
    seen_urls: set[str] = {ad.get("url", "") for ad in raw_ads}

    for page_num in range(2, max_pages + 1):
        print(f"  Page {page_num}/{max_pages}...")
        html = fetch_page(url=URL, page=page_num, ref_id=ref_id)

        if not html:
            print(f"    Page {page_num} ignorée (non accessible).")
            time.sleep(10)
            continue

        raw_ads, _, ref_id = extract_ads_from_next_data(html)

        for ad in raw_ads:
            ad_url = ad.get("url", "")
            if ad_url not in seen_urls:
                all_raw_ads.append(ad)
                seen_urls.add(ad_url)

        time.sleep(2)

    annonces = [parse_annonce(raw) for raw in all_raw_ads]
    annonces.sort(key=lambda a: a.prix)

    # --- Sauvegarde en base de données ---
    if DATABASE_PATH:
        print(f"\nSauvegarde dans la base de données : {DATABASE_PATH}")
        dao = CarDAO(db_path=DATABASE_PATH)
        records = [
            CarRecord(
                marque=a.marque,
                modele=a.modele,
                titre=a.titre,
                prix=a.prix,
                ancien_prix=a.ancien_prix,
                kilometrage=a.kilometrage,
                boite_vitesses=a.boite_vitesses,
                annee=a.annee,
                date_de_publication=a.date_de_publication.isoformat() if a.date_de_publication else None,
                url=a.url,
            )
            for a in annonces
        ]
        count = dao.insert_many(records)
        print(f"  → {count} annonce(s) insérée(s)")
        print(f"  → Total en base : {dao.get_count()} annonce(s)")
    else:
        print("\n⚠ DATABASE_PATH non défini dans .env — aucune sauvegarde en base.")

    # --- Affichage console ---
    print(f"\n{'=' * 70}")
    print(f"  {len(annonces)} annonce(s) unique(s) trouvée(s)")
    print(f"{'=' * 70}\n")

    for idx, annonce in enumerate(annonces, start=1):
        print(f"  [{idx:3d}]")
        print(format_annonce(annonce))
        print()


def _cmd_stats() -> None:
    """Génère les statistiques du dernier scan et les exporte en CSV."""
    if not DATABASE_PATH:
        print("Erreur : DATABASE_PATH non défini dans .env", file=sys.stderr)
        sys.exit(1)

    if not STATISTICS_FILE:
        print("Erreur : STATISTICS_FILE non défini dans .env", file=sys.stderr)
        sys.exit(1)

    dao = CarDAO(db_path=DATABASE_PATH)
    stats = dao.get_stats()

    if not stats:
        print("Aucune donnée disponible dans la base.")
        return

    fieldnames = ["marque", "modele", "annee", "boite_vitesses", "moyenne_prix", "moyenne_km"]
    with open(STATISTICS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(stats)

    print(f"  → {len(stats)} ligne(s) exportée(s) dans {STATISTICS_FILE}")


def main() -> None:
    """Point d'entrée principal du script."""
    parser = argparse.ArgumentParser(
        description="Extraction d'annonces automobiles depuis leboncoin.fr"
    )
    parser.add_argument(
        "--grab-data",
        action="store_true",
        help="Scrape leboncoin et sauvegarde en base",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Génère les statistiques du dernier scan en CSV",
    )

    args = parser.parse_args()

    if args.grab_data:
        _cmd_grab_data()
    elif args.stats:
        _cmd_stats()
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
