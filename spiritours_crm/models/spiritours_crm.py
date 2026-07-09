from odoo import fields, models


class SpiritoursCrm(models.Model):
    _inherit = 'crm.lead'

    x_studio_sitio_web = fields.Char(
        string='Sitio Web',
        related='x_studio_nombre_del_viaje.x_studio_link_del_viaje',
        readonly=True
    )
    x_studio_ext = fields.Integer(string='Ext')
    x_studio_customer_type = fields.Selection([
        ('standard', 'Voyage standard'),
        ('prive', 'Voyage privé'),
        ('catalogue', 'Demander un catalogue'),
        ('agent', 'Agent de voyage')
    ], string='Customer Type')
    x_studio_communication_channel = fields.Selection([
        ('courriel', 'Courriel'),
        ('telephone', 'Téléphone'),
        ('both', 'Courriel et téléphone')
    ], string='Communication Channel')
    x_studio_nombre_del_viaje = fields.Many2one(
        'event.event',
        string='Nombre del viaje (Nom du voyage)'
    )
    x_studio_formulaire_dinscription = fields.Char(
        related='x_studio_nombre_del_viaje.x_studio_formulario_de_inscripcion',
        string='Formulario de inscripción (Formulaire d\'inscription)'
    )
    x_studio_itinerario_itineraire = fields.Char(
        related='x_studio_nombre_del_viaje.x_studio_itinerario',
        string='Itinerario (Itinéraire)'
    )
    x_studio_stock = fields.Integer(
        related='x_studio_nombre_del_viaje.x_studio_stock',
        string='Stock'
    )
    x_studio_fecha_de_salida = fields.Date(
        related='x_studio_nombre_del_viaje.x_studio_fecha_de_salida',
        string='Fecha de salida (Date de départ)'
    )

    x_studio_fecha_del_viaje = fields.Char(
        related='x_studio_nombre_del_viaje.x_studio_fecha_del_viaje',
        string='Fecha del viaje (Date du voyage)'
    )