# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PeriodClose(models.TransientModel):
    _name = "account.period.close"
    _description = "Close the Account Period"

    sure = fields.Boolean('Check this box')
    method = fields.Selection([('stock', 'Close Inventory'), ('cost', 'Close Costing'),
                               ('period', 'Close Period')], 'Close Method')

    @api.model
    def default_get(self, default_fields):
        res = super(PeriodClose, self).default_get(default_fields)
        period_id = self.env.context.get('active_id')
        period = self.env['account.period'].browse(period_id)
        default_method = 'stock'
        if period:
            if period.stock_state == 'done':
                default_method = 'cost'
            elif period.cost_state == 'done':
                default_method = 'period'

        res.update({'method': default_method})
        return res

    def closing(self):
        period_id = self.env.context.get('active_id', False)
        if not period_id:
            raise ValidationError(_("No period active ..."))
        period = self.env['account.period'].browse(period_id)
        if self.method == 'stock':
            period.action_stock_close()
        elif self.method == 'cost':
            period.action_cost_close()
        else:
            period.action_close()
        return {'type': 'ir.actions.act_window_close'}
