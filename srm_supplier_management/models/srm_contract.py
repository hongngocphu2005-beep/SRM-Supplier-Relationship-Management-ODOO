# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import date


class SrmContract(models.Model):
    _name = 'srm.contract'
    _description = 'SRM Supplier Contract'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'end_date'

    name = fields.Char(string='Title', required=True, tracking=True)
    reference = fields.Char(string='Reference', copy=False, readonly=True, default=lambda self: _('New'))
    supplier_id = fields.Many2one('srm.supplier', string='Supplier', required=True,
                                   ondelete='cascade', tracking=True)
    partner_id = fields.Many2one(related='supplier_id.partner_id', store=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id', readonly=True)

    contract_type = fields.Selection([
        ('framework', 'Framework Agreement'),
        ('blanket', 'Blanket Purchase Agreement'),
        ('spot', 'Spot Contract'),
        ('service', 'Service Level Agreement'),
        ('nda', 'Non-Disclosure Agreement'),
    ], default='framework', required=True, tracking=True)

    start_date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    end_date = fields.Date(required=True, tracking=True)
    value = fields.Monetary(string='Contract Value', currency_field='currency_id')
    renewal_alert_days = fields.Integer(default=30, help='Days before expiry to flag as "Expiring".')
    auto_renew = fields.Boolean(string='Auto Renew')
    days_to_expiry = fields.Integer(compute='_compute_days_to_expiry')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('expiring', 'Expiring Soon'),
        ('expired', 'Expired'),
        ('terminated', 'Terminated'),
    ], default='draft', required=True, tracking=True, copy=False)

    attachment_ids = fields.Many2many('ir.attachment', string='Attachments')
    description = fields.Text()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', _('New')) == _('New'):
                vals['reference'] = self.env['ir.sequence'].next_by_code('srm.contract') or _('New')
        return super().create(vals_list)

    @api.depends('end_date')
    def _compute_days_to_expiry(self):
        today = date.today()
        for rec in self:
            rec.days_to_expiry = (rec.end_date - today).days if rec.end_date else 0

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for rec in self:
            if rec.start_date and rec.end_date and rec.end_date < rec.start_date:
                raise ValidationError(_('The end date cannot be earlier than the start date.'))

    def action_activate(self):
        self.write({'state': 'active'})

    def action_terminate(self):
        self.write({'state': 'terminated'})

    def action_renew(self):
        self.ensure_one()
        new_start = self.end_date or fields.Date.context_today(self)
        new_end = fields.Date.add(new_start, years=1)
        new_contract = self.copy({
            'reference': _('New'),
            'state': 'draft',
            'start_date': new_start,
            'end_date': new_end,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Renewed Contract'),
            'res_model': 'srm.contract',
            'view_mode': 'form',
            'res_id': new_contract.id,
        }

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})
