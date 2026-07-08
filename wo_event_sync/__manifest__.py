{
    'name': 'WooCommerce Event Sync',
    'version': '1.0',
    'summary': 'PoC to sync WooCommerce products to Odoo events',
    'author': 'Your Company',
    'category': 'Events',
    'depends': ['event'],
    'data': [
        'views/event_event_view.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}