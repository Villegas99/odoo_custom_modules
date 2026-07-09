from odoo import models, fields, api, _
from ..services.woo_client import WooAPIClient
import logging
from datetime import datetime

_logger = logging.getLogger(__name__)


class EventEvent(models.Model):
    _inherit = 'event.event'

    def _get_meta_value(self, meta_data, key):
        """
        Busca y devuelve el valor de una key específica dentro del array meta_data de WooCommerce.
        
        Args:
            meta_data (list|None): Array de diccionarios con estructura {'id': X, 'key': '...', 'value': '...'}
            key (str): Nombre de la key a buscar (ej. 'bouton_supplementaire_0_url')
        
        Returns:
            str|bool: El valor encontrado como string, o False si no existe o es inválido
        """
        if not meta_data or not isinstance(meta_data, list):
            return False

        for meta in meta_data:
            if not isinstance(meta, dict):
                continue

            if meta.get('key') == key:
                value = meta.get('value')
                if isinstance(value, str) and value.strip():
                    return value.strip()
                return False

        return False

    def _get_accompagnateurs_names(self, meta_data):
        """
        Extrae los nombres de acompañantes del array meta_data de WooCommerce.
        
        Busca específicamente la key 'accompagnateurs_0_nom' que contiene los nombres
        de los acompañantes. Ignora claves de ACF que empiezan con '_' y claves
        relacionadas como 'accompagnateurs' (sin sufijo) que solo contienen contadores.
        
        Args:
            meta_data (list|None): Array de diccionarios de metadatos de WooCommerce
        
        Returns:
            str: Nombres de acompañantes como string, o string vacío si no se encuentra
        """
        # Validar que meta_data sea una lista iterable
        if not meta_data or not isinstance(meta_data, list):
            return ''

        for meta in meta_data:
            if not isinstance(meta, dict):
                continue

            meta_key = meta.get('key', '')

            # Ignorar claves internas de ACF que empiezan con '_'
            if meta_key.startswith('_'):
                continue

            # Ignorar la clave 'accompagnateurs' sin sufijo (solo contiene contador)
            if meta_key == 'accompagnateurs':
                continue

            # Buscar exactamente la clave 'accompagnateurs_0_nom'
            if meta_key == 'accompagnateurs_0_nom':
                value = meta.get('value')

                # Si el valor es None o vacío, devolver string vacío
                if not value:
                    return ''

                # Si el valor es un string, verificar que no sea un prefijo de ACF
                if isinstance(value, str):
                    value = value.strip()
                    # Ignorar si el valor empieza con 'field_' (referencia interna de ACF)
                    if value.startswith('field_'):
                        return ''
                    return value

                # Si el valor es una lista/array, unir elementos con coma y espacio
                if isinstance(value, list):
                    # Filtrar solo strings no vacíos y que no empiecen con 'field_'
                    names = []
                    for item in value:
                        if isinstance(item, str) and item.strip() and not item.strip().startswith('field_'):
                            names.append(item.strip())
                    return ', '.join(names) if names else ''

                # Para cualquier otro tipo, convertir a string si es posible
                try:
                    str_value = str(value).strip()
                    if str_value and not str_value.startswith('field_'):
                        return str_value
                except (ValueError, TypeError):
                    pass

                return ''

        # Si no se encontró la clave, devolver string vacío
        return ''

    def _extract_date_from_title(self, titre_value):
        """
        Intenta extraer información de fecha del valor de 'titre_2'.
        
        Ejemplo de entrada: 'Pèlerinage du 15 février au 1er mars 2027 (15 jours / 13 nuits)'
        Retorna el texto completo ya que contiene la información de fecha del viaje.
        
        Args:
            titre_value (str): Valor del campo 'titre_2' del meta_data
        
        Returns:
            str: El texto con la información de fecha, o string vacío si no es válido
        """
        if not titre_value or not isinstance(titre_value, str):
            return ''
        
        titre_value = titre_value.strip()
        
        # Ignorar referencias internas de ACF
        if titre_value.startswith('field_'):
            return ''
        
        return titre_value

    def _parse_date_reference(self, date_str):
        """
        Convierte una fecha en formato 'YYYYMMDD' a un objeto date de Python.
        
        Ejemplo: '20270215' -> date(2027, 2, 15)
        
        Args:
            date_str (str): Fecha en formato 'YYYYMMDD'
        
        Returns:
            date|bool: Objeto date de Python, o False si el formato es inválido
        """
        if not date_str or not isinstance(date_str, str):
            return False
        
        date_str = date_str.strip()
        
        # Verificar que tenga exactamente 8 dígitos
        if len(date_str) != 8 or not date_str.isdigit():
            _logger.warning(f'Formato de fecha inválido para date_reference: {date_str}')
            return False
        
        try:
            year = int(date_str[0:4])
            month = int(date_str[4:6])
            day = int(date_str[6:8])
            
            # Crear objeto date (esto valida automáticamente que sea una fecha válida)
            from datetime import date
            return date(year, month, day)
        except (ValueError, IndexError) as e:
            _logger.warning(f'Error al parsear fecha date_reference: {date_str} - {str(e)}')
            return False

    def action_sync_woo_products(self):
        """Sincroniza todos los productos desde WooCommerce hacia eventos de Odoo"""
        client = WooAPIClient()
        products = client.fetch_all_products()

        created_count = 0
        updated_count = 0
        error_count = 0

        for prod in products:
            try:
                # Extraer datos del JSON de WooCommerce con valores por defecto seguros
                name = prod.get('name') or 'Producto sin nombre'
                woo_id = prod.get('id')
                permalink = prod.get('permalink') or ''
                sku = prod.get('sku') or ''

                # Convertir precio de string a float con manejo de excepciones
                price_str = prod.get('price') or '0'
                try:
                    price = float(price_str)
                except (ValueError, TypeError):
                    price = 0.0
                    _logger.warning(f'Precio inválido para producto ID {woo_id}: {price_str}')

                # Manejar stock_quantity: solo si manage_stock es True y el valor no es None
                stock = 0
                if prod.get('manage_stock') and prod.get('stock_quantity') is not None:
                    try:
                        stock = int(prod.get('stock_quantity'))
                    except (ValueError, TypeError):
                        stock = 0
                        _logger.warning(f'Stock inválido para producto ID {woo_id}: {prod.get("stock_quantity")}')

                # Extraer valores de meta_data
                meta_data = prod.get('meta_data', [])
                itinerario = self._get_meta_value(meta_data, 'bouton_supplementaire_0_url')
                formulario_inscripcion = self._get_meta_value(meta_data, 'bouton_supplementaire_1_url')
                accompagnateurs = self._get_accompagnateurs_names(meta_data)
                fecha_viaje = self._get_meta_value(meta_data, 'titre_2')
                date_reference = self._get_meta_value(meta_data, 'date_reference')

                # Si se encontró 'titre_2', extraer la información de fecha
                if fecha_viaje:
                    fecha_viaje = self._extract_date_from_title(fecha_viaje)

                # Si se encontró 'date_reference', convertir a objeto date
                fecha_salida = False
                if date_reference:
                    fecha_salida = self._parse_date_reference(date_reference)

                # Buscar producto existente por ID de WooCommerce o SKU
                existing = self.env['event.event'].search([
                    '|',
                    ('x_studio_id', '=', woo_id),
                    '&',
                    ('x_studio_sku', '=', sku),
                    ('x_studio_sku', '!=', False)
                ], limit=1)

                # Preparar valores para crear/actualizar
                vals = {}
                if self._has_field('x_studio_link_del_viaje'):
                    vals['x_studio_link_del_viaje'] = permalink
                if self._has_field('x_studio_id'):
                    vals['x_studio_id'] = woo_id
                if self._has_field('x_studio_sku'):
                    vals['x_studio_sku'] = sku
                if self._has_field('x_studio_price'):
                    vals['x_studio_price'] = price
                if self._has_field('x_studio_stock'):
                    vals['x_studio_stock'] = stock

                # Asignar valores de meta_data si existen
                if self._has_field('x_studio_itinerario') and itinerario:
                    vals['x_studio_itinerario'] = itinerario
                if self._has_field('x_studio_formulario_de_inscripcion') and formulario_inscripcion:
                    vals['x_studio_formulario_de_inscripcion'] = formulario_inscripcion
                # Asignar acompañantes si el campo existe (siempre asignar, incluso string vacío)
                if self._has_field('x_studio_acompañante'):
                    vals['x_studio_acompañante'] = accompagnateurs
                # Asignar fecha del viaje si el campo existe y hay valor
                if self._has_field('x_studio_fecha_del_viaje') and fecha_viaje:
                    vals['x_studio_fecha_del_viaje'] = fecha_viaje
                # Asignar fecha de salida si el campo existe y se pudo parsear la fecha
                if self._has_field('x_studio_fecha_de_salida') and fecha_salida:
                    vals['x_studio_fecha_de_salida'] = fecha_salida

                # Escribir valores en Odoo sin activar tracking
                if existing:
                    existing.with_context(tracking_disable=True).write(vals)
                    updated_count += 1
                    _logger.debug(f'Actualizado evento: {name} (ID Woo: {woo_id})')
                else:
                    vals['name'] = name
                    self.env['event.event'].with_context(tracking_disable=True).create(vals)
                    created_count += 1
                    _logger.debug(f'Creado evento: {name} (ID Woo: {woo_id})')

            except Exception as e:
                error_count += 1
                _logger.error(f'Error procesando producto {prod.get("name", "Desconocido")}: {str(e)}')
                continue

        # Construir mensaje de resultado
        message = f'Creados: {created_count} | Actualizados: {updated_count}'
        if error_count > 0:
            message += f' | Errores: {error_count}'
            notification_type = 'warning'
        else:
            notification_type = 'success'

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Sincronización Completa'),
                'message': _(message),
                'type': notification_type,
                'sticky': False,
            }
        }

    def _has_field(self, field_name):
        """Verifica si el campo existe en el modelo event.event"""
        return field_name in self.env['event.event']._fields