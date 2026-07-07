# VITA Product Database Manager

from pathlib import Path
import json
from core.utils.logger import log_info, log_error
from core.utils.vita_id import generate_vita_id

class DatabaseManager:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent.parent
        self.products_dir = self.base_dir / 'core' / 'database' / 'products'
        self.products_dir.mkdir(exist_ok=True)
        self.load_products()

    def load_products(self):
        self.products = {}
        if self.products_dir.exists():
            for file in self.products_dir.glob('*.json'):
                try:
                    with open(file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        for prod in data:
                            self.products[prod['code']] = prod
                except Exception as e:
                    log_error(f"Error loading {file}: {e}")

    def get_product(self, code: str):
        prod = self.products.get(code)
        if prod:
            log_info(f"Product retrieved: {code}")
            return prod
        log_error(f"Product not found: {code}")
        return None

    def search_products(self, category: str = None, brand: str = None):
        results = list(self.products.values())
        if category:
            results = [p for p in results if p.get('category') == category]
        if brand:
            results = [p for p in results if p.get('brand') == brand]
        return results

db = DatabaseManager()