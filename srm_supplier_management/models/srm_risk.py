# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


PROBABILITY_MAP = {'low': 1, 'medium': 2, 'high': 3}
IMPACT_MAP = {'low': 1, 'medium': 2, 'high': 3}


class SrmRisk(models.Model):
    _name = 'srm.risk'
    _description = 'SRM Supplier Risk Assessment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc'
    _rec_name = 'display_name'

    display_name = fields.Char(compute='_compute_display_name', store=True)
    supplier_id = fields.Many2one('srm.supplier', string='Supplier', required=True,
                                   ondelete='cascade', tracking=True)
    partner_id = fields.Many2one(related='supplier_id.partner_id', store=True)
    date = fields.Date(default=fields.Date.context_today, required=True)

    risk_type = fields.Selection([
        ('financial', 'Financial'),
        ('operational', 'Operational'),
        ('compliance', 'Compliance / Legal'),
        ('geopolitical', 'Geopolitical'),
        ('quality', 'Quality'),
        ('cyber', 'Cybersecurity'),
        ('reputational', 'Reputational'),
    ], required=True, tracking=True)

    probability = fields.Selection([
        ('low', 'Low'), ('medium', 'Medium'), ('high', 'High'),
    ], default='low', required=True, tracking=True)
    impact = fields.Selection([
        ('low', 'Low'), ('medium', 'Medium'), ('high', 'High'),
    ], default='low', required=True, tracking=True)

    risk_score = fields.Integer(compute='_compute_risk_level', store=True)
    risk_level = fields.Selection([
        ('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('critical', 'Critical'),
    ], compute='_compute_risk_level', store=True, tracking=True)

    mitigation_plan = fields.Text()
    responsible_id = fields.Many2one('res.users', string='Responsible',
                                      default=lambda self: self.env.user)
    review_date = fields.Date()

    state = fields.Selection([
        ('open', 'Open'),
        ('mitigating', 'Mitigating'),
        ('closed', 'Closed'),
    ], default='open', required=True, tracking=True, copy=False)

    @api.depends('supplier_id.name', 'risk_type')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = _('%(supplier)s - %(type)s', supplier=rec.supplier_id.name or '',
                                  type=dict(rec._fields['risk_type'].selection).get(rec.risk_type, ''))

    @api.depends('probability', 'impact')
    def _compute_risk_level(self):
        for rec in self:
            score = PROBABILITY_MAP.get(rec.probability, 1) * IMPACT_MAP.get(rec.impact, 1)
            rec.risk_score = score
            if score >= 9:
                rec.risk_level = 'critical'
            elif score >= 6:
                rec.risk_level = 'high'
            elif score >= 3:
                rec.risk_level = 'medium'
            else:
                rec.risk_level = 'low'

    def action_start_mitigation(self):
        self.write({'state': 'mitigating'})

    def action_close(self):
        self.write({'state': 'closed'})

    def action_reopen(self):
        self.write({'state': 'open'})
