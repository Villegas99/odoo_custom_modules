from odoo import fields, models


class SpiritoursEvent(models.Model):
    _inherit = 'event.event'

    x_studio_link_del_viaje = fields.Char(string='Link del viaje (Lien vers le voyage)')
    x_studio_id = fields.Integer(string='ID')
    x_studio_itinerario = fields.Char(string='Itinerario (Itinéraire)')
    x_studio_sku = fields.Char(string='sku')
    x_studio_price = fields.Float(string='Precio (Prix)')
    x_studio_stock = fields.Integer(string='Stock')
    x_studio_acompanante = fields.Char(string='Acompañantes')
    x_studio_formulario_de_inscripcion = fields.Char(string='Formulario de inscripción (Formulaire d inscription)')
    x_studio_fecha_de_salida = fields.Date(string='Fecha de salida (Date de départ)')
    x_studio_fecha_del_viaje = fields.Char(string='Fecha del viaje (Date du voyage)')
    
