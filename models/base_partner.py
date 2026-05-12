# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class PartnerCategory(models.Model):
    _inherit = 'res.partner.category'
    _order = 'code'

    code = fields.Char('Code', size=32)

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        args = args or []
        if name:
            # Be sure name_search is symetric to name_get
            name = name.split(' / ')[-1]
            args = ['|', ('code', operator, name), ('name', operator, name)] + args
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)

    def name_get(self):
        """Modify name_get method"""
        return [(cat.id, '%s%s' % (cat.code and '[%s] ' % cat.code or '', cat.name)) for cat in self]


class ResPartner(models.Model):
    _inherit = 'res.partner'

    nickname = fields.Char('Nickname', size=64)
    is_customer = fields.Boolean('Customer', compute='_compute_customer_supplier', change_default=True, )
    is_supplier = fields.Boolean('Supplier', compute='_compute_customer_supplier', change_default=True, )
    group_sequence_set = fields.Many2one('model.group.sequence', string='Sequence Ref.')

    # # Add 20210907
    # sale_position = fields.Char('Position')

    def _next_group_sequence_ref(self, group_sequence_id):
        group_seq = self.env['model.group.sequence'].browse(group_sequence_id)
        return group_seq.next_code() if group_seq else False

    def _compute_customer_supplier(self):
        search_partner_mode = self.env.context.get('res_partner_search_mode')
        self.is_customer = search_partner_mode == 'customer'
        self.is_supplier = search_partner_mode == 'supplier'

    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        partner = self
        name = partner.ref and '[' + partner.ref + '] ' or ''
        name += partner.name or ''

        if partner.company_name or partner.parent_id:
            if not name and partner.type in ['invoice', 'delivery', 'other']:
                name = dict(self.fields_get(['type'])['type']['selection'])[partner.type]
            if not partner.is_company:
                name = "%s, %s" % (partner.commercial_company_name or partner.parent_id.name, name)

        if self._context.get('short_address_only'):
            name = partner._display_short_address()
        if self._context.get('with_short_address'):
            name = name + "\n" + partner._display_short_address()
        if self._context.get('show_address_only'):
            name = partner._display_address(without_company=True)
        if self._context.get('show_address'):
            name = name + "\n" + partner._display_address(without_company=True)
        name = name.replace('\n\n', '\n')
        name = name.replace('\n\n', '\n')
        if self._context.get('address_inline'):
            name = name.replace('\n', ', ')
        if self._context.get('show_email') and partner.email:
            name = "%s <%s>" % (name, partner.email)
        if self._context.get('html_format'):
            name = name.replace('\n', '<br/>')
        if self._context.get('show_vat') and partner.vat:
            name = "%s ‒ %s" % (name, partner.vat)
        return name

    def _display_short_address(self):
        """
        The purpose of this function is to build and return a short address formatted
        accordingly to the standards of the country where it belongs.
        :return: the address formatted in a display
        :rtype: string
        """
        address_format = "%(street)s %(city)s %(state_name)s %(zip)s"
        args = {
            'street': self.street or '',
            'city': self.city and ', %s' % self.city or '',
            'state_name': self.state_id and ', %s' % self.state_id.name or '',
            'zip': self.zip and ' (zip: %s)' % self.zip or '',
        }

        return address_format % args

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        """Modify _name_search method"""
        args = args or []
        if name:
            args = ['|', '|', ('ref', operator, name), ('name', operator, name), ('nickname', operator, name)] + args
        partner_ids = self._search(args, limit=limit, access_rights_uid=name_get_uid)
        if partner_ids:
            return partner_ids

        return super(ResPartner, self)._name_search(name=name, args=args, operator=operator, limit=limit, name_get_uid=name_get_uid)

    @api.onchange('is_customer', 'is_supplier', 'ref')
    def onchange_customer_supplier(self):
        """Handle customer or supplier change"""
        domain = {'group_sequence_set': ['|', ('model_type', '=', 'customer'), ('model_type', '=', 'supplier')]}
        if not self.ref or self.ref in [False, '']:
            if self.is_customer:
                domain = {'group_sequence_set': [('model_type', '=', 'customer')]}
            elif self.is_supplier:
                domain = {'group_sequence_set': [('model_type', '=', 'supplier')]}
        return {'domain': domain}

    @api.depends('is_company', 'name', 'parent_id.name', 'type', 'company_name', 'ref')
    def _compute_display_name(self):
        super(ResPartner, self)._compute_display_name()

    @api.model_create_multi
    def create(self, vals_list):
        """Batch-safe partner creation with group sequence reference auto-generation."""
        for vals in vals_list:
            if not vals.get("ref") and vals.get("group_sequence_set"):
                vals["ref"] = self._next_group_sequence_ref(vals.get("group_sequence_set"))

        partners = super(ResPartner, self).create(vals_list)
        return partners


    def write(self, vals):
        if len(self) > 1:
            result = True
            for partner in self:
                result = super(ResPartner, partner).write(partner._prepare_group_sequence_vals(vals)) and result
            return result

        vals = self._prepare_group_sequence_vals(vals)
        super(ResPartner, self).write(vals)
        return True

    def _prepare_group_sequence_vals(self, vals):
        vals = dict(vals)
        for partner in self:
            if not vals.get('ref', partner.ref):
                group_sequence = vals.get('group_sequence_set') or partner.group_sequence_set.id
                if group_sequence:
                    vals['ref'] = self._next_group_sequence_ref(group_sequence)
        return vals


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    branch_name = fields.Char('Branch Name')
    branch_address = fields.Char('Branch Address')

    @api.onchange('bank_id')
    def _onchange_bank(self):
        for rec in self:
            if rec.bank_id and not rec.branch_name:
                rec.branch_name = rec.bank_id.name

