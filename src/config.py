"""Shared paths and constants for the Olist analytics pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
TABLEAU_DIR = ROOT / "data" / "tableau"
DB_PATH = ROOT / "data" / "db" / "olist.db"
SQL_DIR = ROOT / "sql"
REPORTS_DIR = ROOT / "reports"
FIG_DIR = REPORTS_DIR / "figures"
TABLE_DIR = REPORTS_DIR / "tables"

SOURCE_URL = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets"

RAW_FILES = [
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]

# Orders in these statuses never turned into a sale, so they are excluded from revenue.
NON_REVENUE_STATUSES = {"canceled", "unavailable"}

# The first and last months of the dataset are partial (a handful of orders),
# so trend analysis uses this window.
ANALYSIS_START = "2017-01-01"
ANALYSIS_END = "2018-08-31"

# Brazilian state code -> (state name, region)
BR_STATES = {
    "AC": ("Acre", "North"), "AL": ("Alagoas", "Northeast"), "AM": ("Amazonas", "North"),
    "AP": ("Amapá", "North"), "BA": ("Bahia", "Northeast"), "CE": ("Ceará", "Northeast"),
    "DF": ("Distrito Federal", "Central-West"), "ES": ("Espírito Santo", "Southeast"),
    "GO": ("Goiás", "Central-West"), "MA": ("Maranhão", "Northeast"),
    "MG": ("Minas Gerais", "Southeast"), "MS": ("Mato Grosso do Sul", "Central-West"),
    "MT": ("Mato Grosso", "Central-West"), "PA": ("Pará", "North"), "PB": ("Paraíba", "Northeast"),
    "PE": ("Pernambuco", "Northeast"), "PI": ("Piauí", "Northeast"), "PR": ("Paraná", "South"),
    "RJ": ("Rio de Janeiro", "Southeast"), "RN": ("Rio Grande do Norte", "Northeast"),
    "RO": ("Rondônia", "North"), "RR": ("Roraima", "North"), "RS": ("Rio Grande do Sul", "South"),
    "SC": ("Santa Catarina", "South"), "SE": ("Sergipe", "Northeast"), "SP": ("São Paulo", "Southeast"),
    "TO": ("Tocantins", "North"),
}

# Two categories in the product table are missing from Olist's translation file.
EXTRA_CATEGORY_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_and_food_preparers",
}
