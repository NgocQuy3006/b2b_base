# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class Employee(models.Model):
    _inherit = 'hr.employee'

    code = fields.Char('Employee No.', size=32, help='Employee ID', copy=False, index=True)
    group_sequence_set = fields.Many2one('model.group.sequence', string='Sequence Ref.')

    _sql_constraints = [
        ('code',
         'unique (code)',
         'Employee Number must be unique !')
    ]

    def _next_group_sequence_code(self, group_sequence_id):
        group_seq = self.env['model.group.sequence'].browse(group_sequence_id)
        return group_seq.next_code() if group_seq else False

    @api.model_create_multi
    def create(self, vals_list):
        """Batch-safe employee creation with auto-generated employee code."""
        for vals in vals_list:
            if vals.get("code") in [False, ""] and vals.get("group_sequence_set"):
                vals["code"] = self._next_group_sequence_code(vals.get("group_sequence_set"))

        employees = super(Employee, self).create(vals_list)
        return employees


    def write(self, vals):
        if len(self) > 1:
            result = True
            for employee in self:
                result = super(Employee, employee).write(employee._prepare_group_sequence_vals(vals)) and result
            return result

        vals = self._prepare_group_sequence_vals(vals)
        return super(Employee, self).write(vals)

    def _prepare_group_sequence_vals(self, vals):
        vals = dict(vals)
        for employee in self:
            code = vals.get('code', employee.code)
            if code in [False, 'New', ''] and (vals.get('group_sequence_set') or employee.group_sequence_set):
                group_sequence = vals.get('group_sequence_set') or employee.group_sequence_set.id
                vals['code'] = self._next_group_sequence_code(group_sequence)
        return vals
