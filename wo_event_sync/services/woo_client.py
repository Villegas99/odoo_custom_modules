import urllib.request
import urllib.parse
import base64
import json
import os
import ssl

EXCLUDED_CATEGORY_IDS = {18}  # "Non classé"

class WooAPIClient:
    """Cliente para consumir la API de WooCommerce usando urllib y variables de entorno"""
    BASE_URL = "https://spiritours.com/wp-json/wc/v3/products"

    def __init__(self):
        self.consumer_key = os.environ.get('WOO_CONSUMER_KEY', '')
        self.consumer_secret = os.environ.get('WOO_CONSUMER_SECRET', '')
        if not self.consumer_key or not self.consumer_secret:
            raise ValueError("Faltan las credenciales de WooCommerce en las variables de entorno.")
        self.ssl_context = ssl.create_default_context()
        self.ssl_context.check_hostname = False
        self.ssl_context.verify_mode = ssl.CERT_NONE

    def _get_headers(self):
        credentials = f"{self.consumer_key}:{self.consumer_secret}"
        encoded = base64.b64encode(credentials.encode('utf-8')).decode('utf-8')
        return {
            'Authorization': f'Basic {encoded}',
            'Content-Type': 'application/json'
        }

    @staticmethod
    def _is_excluded(product):
        categories = product.get('categories', []) or []
        return any(cat.get('id') in EXCLUDED_CATEGORY_IDS for cat in categories)

    def fetch_all_products(self, page_size=100):
        """Obtiene todos los productos de WooCommerce con paginación automática,
        omitiendo los que pertenecen a la categoría 'Non classé' (id: 18)."""
        all_products = []
        page = 1
        while True:
            params = urllib.parse.urlencode({
                'per_page': page_size,
                'page': page,
                'status': 'publish'
            })
            url = f"{self.BASE_URL}?{params}"
            request = urllib.request.Request(url, headers=self._get_headers(), method='GET')
            try:
                with urllib.request.urlopen(request, context=self.ssl_context) as response:
                    batch = json.loads(response.read().decode('utf-8'))
                    if not batch:
                        break
                    filtered_batch = [p for p in batch if not self._is_excluded(p)]
                    all_products.extend(filtered_batch)
                    if len(batch) < page_size:
                        break
                    page += 1
            except urllib.error.HTTPError as e:
                raise Exception(f"Error HTTP {e.code} en WooCommerce API (página {page}): {e.reason}")
            except urllib.error.URLError as e:
                raise Exception(f"Error de conexión a WooCommerce API (página {page}): {e.reason}")
        return all_products