# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class SrmEvaluation(models.Model):
    _name = 'srm.evaluation'
    _description = 'SRM Supplier Evaluation'
    _inherit = ['mail.thread']
    _order = 'date desc, id desc'
    _rec_name = 'display_name'

    display_name = fields.Char(compute='_compute_display_name', store=True)
    supplier_id = fields.Many2one('srm.supplier', string='Supplier', required=True,
                                   ondelete='cascade', tracking=True)
    partner_id = fields.Many2one(related='supplier_id.partner_id', store=True)
    date = fields.Date(default=fields.Date.context_today, required=True, tracking=True)
    evaluator_id = fields.Many2one('res.users', string='Evaluator',
                                    default=lambda self: self.env.user, tracking=True)
    period_from = fields.Date(string='Period From')
    period_to = fields.Date(string='Period To')

    quality_score = fields.Float(string='Quality (0-10)', default=0.0)
    delivery_score = fields.Float(string='Delivery (0-10)', default=0.0)
    price_score = fields.Float(string='Price / Cost (0-10)', default=0.0)
    service_score = fields.Float(string='Service (0-10)', default=0.0)
    communication_score = fields.Float(string='Communication (0-10)', default=0.0)

    quality_weight = fields.Float(default=30.0)
    delivery_weight = fields.Float(default=25.0)
    price_weight = fields.Float(default=20.0)
    service_weight = fields.Float(default=15.0)
    communication_weight = fields.Float(default=10.0)

    total_score = fields.Float(compute='_compute_total_score', store=True, digits=(4, 2))
    grade = fields.Selection([
        ('a', 'A - Excellent'),
        ('b', 'B - Good'),
        ('c', 'C - Acceptable'),
        ('d', 'D - Poor'),
    ], compute='_compute_total_score', store=True)

    comments = fields.Text()
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('validated', 'Validated'),
        ('rejected', 'Rejected'),
    ], default='draft', required=True, tracking=True, copy=False)

    @api.depends('supplier_id.name', 'date')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = _('%(supplier)s - %(date)s', supplier=rec.supplier_id.name or '', date=rec.date or '')

    @api.depends('quality_score', 'delivery_score', 'price_score', 'service_score', 'communication_score',
                 'quality_weight', 'delivery_weight', 'price_weight', 'service_weight', 'communication_weight')
    def _compute_total_score(self):
        for rec in self:
            total_weight = (rec.quality_weight + rec.delivery_weight + rec.price_weight
                             + rec.service_weight + rec.communication_weight) or 1.0
            weighted = (
                rec.quality_score * rec.quality_weight
                + rec.delivery_score * rec.delivery_weight
                + rec.price_score * rec.price_weight
                + rec.service_score * rec.service_weight
                + rec.communication_score * rec.communication_weight
            )
            rec.total_score = weighted / total_weight
            has_scores = any([rec.quality_score, rec.delivery_score, rec.price_score,
                               rec.service_score, rec.communication_score])
            if not has_scores:
                rec.grade = False
            elif rec.total_score >= 8.5:
                rec.grade = 'a'
            elif rec.total_score >= 7:
                rec.grade = 'b'
            elif rec.total_score >= 5:
                rec.grade = 'c'
            else:
                rec.grade = 'd'

    @api.constrains('quality_score', 'delivery_score', 'price_score', 'service_score', 'communication_score')
    def _check_scores(self):
        for rec in self:
            for field_name in ('quality_score', 'delivery_score', 'price_score',
                                'service_score', 'communication_score'):
                value = rec[field_name]
                if value < 0 or value > 10:
                    raise ValidationError(_('All scores must be between 0 and 10.'))

    def action_submit(self):
        self.write({'state': 'submitted'})

    def action_validate(self):
        self.write({'state': 'validated'})

    def action_reject(self):
        self.write({'state': 'rejected'})

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})
