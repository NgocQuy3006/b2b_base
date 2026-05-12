# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields, api, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    use_product_conversion = fields.Boolean('Use Product Conversion', config_parameter='stock.use_product_conversion')
    product_sequence = fields.Selection([
        ('seq_categ', 'Category Sequence'),
        ('seq_group', 'Base Group Sequence')], string="Product Sequence Setting",
        required=True, default='seq_categ',
        config_parameter='stock.product_sequence')

