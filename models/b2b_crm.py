from odoo import models, fields, api


class CRMLead(models.Model):
    _inherit = 'crm.lead'

    close_rate = fields.Float(
        string='Porcentaje de cierre',
        widget='percentage',
        compute='_compute_close_rate',
        store=True,
        readonly=False,
        help='Porcentaje de probabilidad de cierre basado en la etapa',
        digits=(16, 2)  # Esto ayuda al formato del porcentaje
    )

    @api.depends('stage_id')
    def _compute_close_rate(self):
        """Actualiza el close_rate según la etapa del lead"""
        stage_rates = {
            'Generar Interés': 0,
            'Interesado': 10,
            'Reunión consultiva': 20,
            'Oportunidad precalificada': 30,
            'Oportunidad calificada': 60,
            'Fortalecimiento': 80,
            'Proceso de cierre': 90,
            'Cerrado': 100,
        }
        
        for lead in self:
            if lead.stage_id and lead.stage_id.name in stage_rates:
                # Dividimos entre 100 para que el widget percentage lo muestre correctamente
                lead.close_rate = stage_rates[lead.stage_id.name] / 100.0
            else:
                lead.close_rate = 0.0