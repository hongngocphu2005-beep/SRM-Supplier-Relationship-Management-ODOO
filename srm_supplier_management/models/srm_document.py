# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from datetime import date, timedelta


class SrmDocument(models.Model):
    _name = 'srm.document'
    _description = 'SRM Supplier Document'
    _order = 'expiry_date'

    name = fields.Char(required=True)
    supplier_id = fields.Many2one('srm.supplier', string='Supplier', required=True, ondelete='cascade')
    partner_id = fields.Many2one(related='supplier_id.partner_id', store=True)
    document_type = fields.Selection([
        ('certificate', 'Certificate'),
        ('license', 'License'),
        ('insurance', 'Insurance'),
        ('tax_certificate', 'Tax Certificate'),
        ('quality_certificate', 'Quality Certificate (ISO, etc.)'),
        ('contract_attachment', 'Contract Attachment'),
        ('other', 'Other'),
    ], default='certificate', required=True)

    file = fields.Binary(string='File')
    file_name = fields.Char(string='File Name')

    issue_date = fields.Date()
    expiry_date = fields.Date()
    reminder_days = fields.Integer(default=30, help='Days before expiry to be flagged as "Expiring Soon".')

    state = fields.Selection([
        ('valid', 'Valid'),
        ('expiring_soon', 'Expiring Soon'),
        ('expired', 'Expired'),
        ('no_expiry', 'No Expiry'),
    ], compute='_compute_state', store=True)

    notes = fields.Text()

    @api.depends('expiry_date', 'reminder_days')
    def _compute_state(self):
        today = date.today()
        for rec in self:
            if not rec.expiry_date:
                rec.state = 'no_expiry'
            elif rec.expiry_date < today:
                rec.state = 'expired'
            elif rec.expiry_date <= today + timedelta(days=rec.reminder_days or 0):
                rec.state = 'expiring_soon'
            else:
                rec.state = 'valid'
