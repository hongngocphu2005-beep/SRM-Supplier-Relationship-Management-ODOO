# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SrmSupplierCategory(models.Model):
    _name = 'srm.supplier.category'
    _description = 'SRM Supplier Category'
    _order = 'sequence, name'

    name = fields.Char(required=True, translate=True)
    code = fields.Char()
    sequence = fields.Integer(default=10)
    color = fields.Integer(string='Color')
    active = fields.Boolean(default=True)
    description = fields.Text()
    supplier_count = fields.Integer(compute='_compute_supplier_count')

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'The category code must be unique!'),
    ]

    def _compute_supplier_count(self):
        data = self.env['srm.supplier']._read_group(
            [('category_id', 'in', self.ids)], ['category_id'], ['__count']
        )
        mapped = {category.id: count for category, count in data}
        for rec in self:
            rec.supplier_count = mapped.get(rec.id, 0)

    def action_view_suppliers(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Suppliers',
            'res_model': 'srm.supplier',
            'view_mode': 'list,form,kanban',
            'domain': [('category_id', '=', self.id)],
            'context': {'default_category_id': self.id},
        }
