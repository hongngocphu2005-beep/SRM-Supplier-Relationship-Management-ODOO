# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from datetime import date


class SrmSupplier(models.Model):
    _name = 'srm.supplier'
    _description = 'SRM Supplier'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'
    _rec_name = 'name'

    code = fields.Char(string='Supplier Code', copy=False, readonly=True, default=lambda self: _('New'))
    partner_id = fields.Many2one(
        'res.partner', string='Partner', required=True, tracking=True, ondelete='restrict',
        help='The contact/company record in Odoo linked to this SRM supplier. '
             'Any contact can be proposed here; it is only marked as an official '
             'vendor (supplier rank) once approved.')
    name = fields.Char(related='partner_id.name', store=True, readonly=True, index=True)
    category_id = fields.Many2one('srm.supplier.category', string='Category', tracking=True)
    tag_ids = fields.Many2many('res.partner.category', string='Tags')
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id', readonly=True)
    user_id = fields.Many2one('res.users', string='Account Manager', tracking=True,
                               default=lambda self: self.env.user)

    state = fields.Selection([
        ('draft', 'New'),
        ('qualification', 'Under Qualification'),
        ('qualified', 'Qualified'),
        ('approved', 'Approved'),
        ('suspended', 'Suspended'),
        ('blacklisted', 'Blacklisted'),
    ], string='Status', default='draft', required=True, tracking=True, copy=False)

    # Related contact info (readonly convenience fields)
    email = fields.Char(related='partner_id.email', readonly=False)
    phone = fields.Char(related='partner_id.phone', readonly=False)
    website = fields.Char(related='partner_id.website', readonly=False)
    street = fields.Char(related='partner_id.street', readonly=False)
    city = fields.Char(related='partner_id.city', readonly=False)
    country_id = fields.Many2one(related='partner_id.country_id', readonly=False)
    vat = fields.Char(related='partner_id.vat', readonly=False)

    payment_term_id = fields.Many2one('account.payment.term', string='Payment Terms')

    onboarding_date = fields.Date(default=fields.Date.context_today)
    approval_date = fields.Date(readonly=True, copy=False)
    approved_by = fields.Many2one('res.users', readonly=True, copy=False)
    suspend_reason = fields.Text(copy=False)

    notes = fields.Text()

    # One2many relations
    evaluation_ids = fields.One2many('srm.evaluation', 'supplier_id', string='Evaluations')
    contract_ids = fields.One2many('srm.contract', 'supplier_id', string='Contracts')
    document_ids = fields.One2many('srm.document', 'supplier_id', string='Documents')
    risk_ids = fields.One2many('srm.risk', 'supplier_id', string='Risk Assessments')

    evaluation_count = fields.Integer(compute='_compute_counts')
    contract_count = fields.Integer(compute='_compute_counts')
    document_count = fields.Integer(compute='_compute_counts')
    risk_count = fields.Integer(compute='_compute_counts')
    active_contract_count = fields.Integer(compute='_compute_counts')
    expiring_document_count = fields.Integer(compute='_compute_counts')

    # Scorecard
    quality_score = fields.Float(compute='_compute_scores', store=True, digits=(4, 2))
    delivery_score = fields.Float(compute='_compute_scores', store=True, digits=(4, 2))
    price_score = fields.Float(compute='_compute_scores', store=True, digits=(4, 2))
    service_score = fields.Float(compute='_compute_scores', store=True, digits=(4, 2))
    overall_score = fields.Float(compute='_compute_scores', store=True, digits=(4, 2),
                                  help='Average of validated evaluation scores (0-10).')
    grade = fields.Selection([
        ('a', 'A - Excellent'),
        ('b', 'B - Good'),
        ('c', 'C - Acceptable'),
        ('d', 'D - Poor'),
        ('none', 'Not Evaluated'),
    ], compute='_compute_scores', store=True)

    risk_level = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ], compute='_compute_risk_level', store=True, tracking=True)

    # Purchase KPIs
    purchase_order_count = fields.Integer(compute='_compute_purchase_kpis')
    total_purchase_amount = fields.Monetary(compute='_compute_purchase_kpis', currency_field='currency_id')
    on_time_delivery_rate = fields.Float(compute='_compute_purchase_kpis', digits=(5, 2))
    last_order_date = fields.Date(compute='_compute_purchase_kpis')

    _sql_constraints = [
        ('partner_uniq', 'unique(partner_id)', 'This partner already has an SRM supplier record!'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code', _('New')) == _('New'):
                vals['code'] = self.env['ir.sequence'].next_by_code('srm.supplier') or _('New')
        return super().create(vals_list)

    def _compute_counts(self):
        for rec in self:
            rec.evaluation_count = len(rec.evaluation_ids)
            rec.contract_count = len(rec.contract_ids)
            rec.document_count = len(rec.document_ids)
            rec.risk_count = len(rec.risk_ids)
            rec.active_contract_count = len(rec.contract_ids.filtered(lambda c: c.state == 'active'))
            rec.expiring_document_count = len(rec.document_ids.filtered(lambda d: d.state == 'expiring_soon'))

    @api.depends('evaluation_ids.state', 'evaluation_ids.quality_score', 'evaluation_ids.delivery_score',
                 'evaluation_ids.price_score', 'evaluation_ids.service_score', 'evaluation_ids.total_score')
    def _compute_scores(self):
        for rec in self:
            valid = rec.evaluation_ids.filtered(lambda e: e.state == 'validated')
            if valid:
                rec.quality_score = sum(valid.mapped('quality_score')) / len(valid)
                rec.delivery_score = sum(valid.mapped('delivery_score')) / len(valid)
                rec.price_score = sum(valid.mapped('price_score')) / len(valid)
                rec.service_score = sum(valid.mapped('service_score')) / len(valid)
                rec.overall_score = sum(valid.mapped('total_score')) / len(valid)
            else:
                rec.quality_score = rec.delivery_score = rec.price_score = rec.service_score = 0.0
                rec.overall_score = 0.0
            if not valid:
                rec.grade = 'none'
            elif rec.overall_score >= 8.5:
                rec.grade = 'a'
            elif rec.overall_score >= 7:
                rec.grade = 'b'
            elif rec.overall_score >= 5:
                rec.grade = 'c'
            else:
                rec.grade = 'd'

    @api.depends('risk_ids.risk_level', 'risk_ids.state')
    def _compute_risk_level(self):
        order = {'low': 0, 'medium': 1, 'high': 2, 'critical': 3}
        for rec in self:
            open_risks = rec.risk_ids.filtered(lambda r: r.state != 'closed')
            if not open_risks:
                rec.risk_level = 'low'
            else:
                rec.risk_level = max(open_risks.mapped('risk_level'), key=lambda lv: order.get(lv, 0))

    @api.depends('partner_id')
    def _compute_purchase_kpis(self):
        PurchaseOrder = self.env['purchase.order']
        has_effective_date = 'effective_date' in PurchaseOrder._fields
        for rec in self:
            partners = rec.partner_id | rec.partner_id.child_ids
            orders = PurchaseOrder.search([
                ('partner_id', 'in', partners.ids),
                ('state', 'in', ['purchase', 'done']),
            ])
            rec.purchase_order_count = len(orders)
            rec.total_purchase_amount = sum(orders.mapped('amount_total'))
            rec.last_order_date = max(orders.mapped('date_order')).date() if orders else False
            if has_effective_date:
                # 'effective_date' (actual receipt date) is only available when the
                # 'stock'/'purchase_stock' bridge module is installed alongside 'purchase'.
                relevant = orders.filtered(lambda o: o.effective_date and o.date_planned)
                if relevant:
                    on_time = relevant.filtered(
                        lambda o: o.effective_date and o.effective_date <= o.date_planned)
                    rec.on_time_delivery_rate = (len(on_time) / len(relevant)) * 100.0
                else:
                    rec.on_time_delivery_rate = 0.0
            else:
                # Inventory app not installed: no receipt data available to measure lateness.
                rec.on_time_delivery_rate = 0.0

    # ---- Workflow actions ----
    def action_start_qualification(self):
        self.write({'state': 'qualification'})

    def action_qualify(self):
        self.write({'state': 'qualified'})

    def action_approve(self):
        for rec in self:
            rec.write({
                'state': 'approved',
                'approval_date': fields.Date.context_today(rec),
                'approved_by': self.env.user.id,
            })
            rec.partner_id.write({'supplier_rank': max(rec.partner_id.supplier_rank, 1)})

    def action_suspend(self):
        self.write({'state': 'suspended'})

    def action_blacklist(self):
        self.write({'state': 'blacklisted'})

    def action_reset_to_draft(self):
        self.write({'state': 'draft', 'approval_date': False, 'approved_by': False})

    # ---- Smart button actions ----
    def action_view_evaluations(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': _('Evaluations'),
            'res_model': 'srm.evaluation', 'view_mode': 'list,form',
            'domain': [('supplier_id', '=', self.id)],
            'context': {'default_supplier_id': self.id},
        }

    def action_view_contracts(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': _('Contracts'),
            'res_model': 'srm.contract', 'view_mode': 'list,form',
            'domain': [('supplier_id', '=', self.id)],
            'context': {'default_supplier_id': self.id},
        }

    def action_view_documents(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': _('Documents'),
            'res_model': 'srm.document', 'view_mode': 'list,form',
            'domain': [('supplier_id', '=', self.id)],
            'context': {'default_supplier_id': self.id},
        }

    def action_view_risks(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': _('Risk Assessments'),
            'res_model': 'srm.risk', 'view_mode': 'list,form',
            'domain': [('supplier_id', '=', self.id)],
            'context': {'default_supplier_id': self.id},
        }

    def action_view_purchase_orders(self):
        self.ensure_one()
        partners = self.partner_id | self.partner_id.child_ids
        return {
            'type': 'ir.actions.act_window', 'name': _('Purchase Orders'),
            'res_model': 'purchase.order', 'view_mode': 'list,form',
            'domain': [('partner_id', 'in', partners.ids)],
        }

    # ---- Cron helpers ----
    @api.model
    def _cron_check_expiries(self):
        """Scheduled action: refresh contract/document states and notify owners."""
        today = date.today()
        contracts = self.env['srm.contract'].search([('state', 'in', ['active'])])
        for contract in contracts:
            if contract.end_date and contract.end_date < today:
                contract.state = 'expired'
            elif contract.end_date and (contract.end_date - today).days <= contract.renewal_alert_days:
                contract.state = 'expiring'
        documents = self.env['srm.document'].search([('expiry_date', '!=', False)])
        documents._compute_state()  # force refresh of stored state against today's date
        for doc in documents:
            supplier = doc.supplier_id
            if doc.state == 'expiring_soon' and supplier.user_id:
                supplier.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary=_('Document "%s" is expiring soon', doc.name),
                    user_id=supplier.user_id.id,
                )
        return True
