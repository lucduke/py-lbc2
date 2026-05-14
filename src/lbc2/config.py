"""
Configuration du package lbc2.

Charge les variables d'environnement depuis .env et expose
les constantes et paramètres utilisés par le scraper.
"""

# --- Imports ---
import os

from dotenv import load_dotenv

# --- Initialisation ---
load_dotenv()

# --- Variables d'environnement ---
URL: str | None = os.getenv("URL")
DATABASE_PATH: str | None = os.getenv("DATABASE_PATH")
STATISTICS_FILE: str | None = os.getenv("STATISTICS_FILE")

# --- Headers HTTP ---
HEADERS: dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://www.google.com/",
}

# --- Mapping métier ---
GEARBOX_LABELS: dict[str, str] = {
    "1": "Manuelle",
    "2": "Automatique",
}
