# -*- coding: utf-8 -*-
{
    'name': 'Supplier Relationship Management (SRM)',
    'version': '18.0.1.0.0',
    'category': 'Purchases',
    'summary': 'Qualify, evaluate, contract and monitor risk for your suppliers',
    'description': """
Supplier Relationship Management
=================================
A complete SRM module for Odoo 18:

* Supplier lifecycle management (Draft -> Qualification -> Qualified -> Approved -> Suspended / Blacklisted)
* Supplier scorecards / performance evaluations (quality, delivery, price, service, communication)
* Supplier contract management with expiry alerts and renewal tracking
* Supplier document management (certificates, licenses, insurance) with expiry tracking
* Supplier risk assessment (probability x impact risk matrix, mitigation plans)
* Automatic KPIs computed from Purchase Orders (spend, on-time delivery, order count)
* Dashboard / Kanban views, smart buttons, activities & chatter, automated reminders (cron)
* Dedicated security groups (SRM User / SRM Manager)
""",
    'author': 'Hồng Ngọc Phú',
    'website': '',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'purchase', 'account'],
    'images': [
        'static/description/srm_real.jpg',
        'static/description/banner.png',
    ],
    'data': [
        'security/srm_security.xml',
        'security/ir.model.access.csv',
        'data/srm_sequence.xml',
        'data/srm_cron.xml',
        'views/srm_supplier_views.xml',
        'views/srm_evaluation_views.xml',
        'views/srm_contract_views.xml',
        'views/srm_document_views.xml',
        'views/srm_risk_views.xml',
        'views/srm_supplier_category_views.xml',
        'views/srm_menus.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
