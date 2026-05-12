# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PeriodOpen(models.TransientModel):
    _name = "account.period.open"
    _description = "Opening the Account Period"

    method = fields.Selection([('stock', 'Open Inventory'), ('cost', 'Open Costing'),
                               ('period', 'Open Period')], 'Open Method')

    @api.model
    def default_get(self, default_fields):
        res = super(PeriodOpen, self).default_get(default_fields)
        period_id = self.env.context.get('active_id')
        period = self.env['account.period'].browse(period_id)
        default_method = 'period'
        if period:
            if period.stock_state == 'done':
                default_method = 'stock'
            elif period.cost_state == 'done':
                default_method = 'cost'

        res.update({'method': default_method})
        return res

    def opening(self):
        period_id = self.env.context.get('active_id', False)
        if not period_id:
            raise ValidationError(_("No period active ..."))
        period = self.env['account.period'].browse(period_id)
        if self.method == 'stock':
            period.action_stock_open()
        elif self.method == 'cost':
            period.action_cost_open()
        else:
            period.action_open()
        return {'type': 'ir.actions.act_window_close'}
