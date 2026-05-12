# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    "name": "B2B Base",
    "version": "19.0.0.0.1",
    "category": "Bispro/Tools",
    "summary": "B2B Base Customize",
    "description": """
B2B Base customize and modify:
=========================
This module is b2b base module used to all b2b project technology

Key Features
------------
* Customize category and product with multi uom and conversion.
* Additional inter-conversion feature for the product.
* We can search and find product and category by category code.
* And we also can search and find product by product short name.
* Define Fiscal Year and Period for Control Transactions and Report.
* Number Speaker by lang setting and so on ...
""",
    "author": "B2B Technology, Kiet La,",
    "support": "latuankiet@gmail.com",
    "website": "https://b2btech.com.vn",
    "images": [],
    "depends": [
        "base",
        "hr",
        "product",
        "contacts",
        "sale_stock",
        "purchase_stock",
        "stock_account",
        "b2b_base_sequence",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/account_group_data.xml",
        "wizard/open_period_view.xml",
        "wizard/close_period_view.xml",
        "views/account_tax_view.xml",
        "views/account_views.xml",
        "views/account_menus.xml",
        "views/account_group_views.xml",
        "views/product_category_view.xml",
        "views/product_view.xml",
        "views/uom_conversion_view.xml",
        "views/partner_view.xml",
        "views/employee_view.xml",
        "views/fiscalyear_views.xml",
        "views/base_config_settings_views.xml",
    ],
    "installable": True,
    "auto_install": False,
    "application": True,
    "license": "AGPL-3",
    "post_init_hook": "_post_init_hook",
}
