# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).


from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from dateutil.relativedelta import relativedelta
from odoo.tools import date_utils as du
from odoo.osv import expression


class FiscalYear(models.Model):
    _name = "account.fiscalyear"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Fiscal Year of Account Finance."
    _order = "date_start, id"

    name = fields.Char('Fiscal Year', required=True, index=True)
    code = fields.Char('Code', required=True, index=True)
    company_id = fields.Many2one('res.company', 'Company', index=True, required=True,
                                 default=lambda self: self.env.user.company_id)
    date_start = fields.Date('Start Date', required=True)
    date_stop = fields.Date('End Date', required=True)
    period_ids = fields.One2many('account.period', 'fiscalyear_id', 'Periods', copy=False)
    quarter_ids = fields.One2many('fiscalyear.quarter', 'fiscalyear_id', 'Quarter of Year', copy=False)
    half_year_ids = fields.One2many('fiscalyear.half', 'fiscalyear_id', 'Half of Year', copy=False)
    state = fields.Selection([('draft', 'Open'), ('done', 'Closed')], 'State', readonly=True, default='draft', tracking=True)
    is_periods_create = fields.Boolean('Periods Created?', compute='_compute_period')
    start_datetime = fields.Datetime(compute='_compute_dates_range', store=True)
    end_datetime = fields.Datetime(compute='_compute_dates_range', store=True)

    _sql_constraints = [
        ('name_company_uniq', 'unique(name, company_id)', 'The name of the fiscal year must be unique per company!'),
    ]

    @api.depends('period_ids')
    def _compute_period(self):
        for rec in self:
            rec.is_periods_create = (len(self.period_ids) > 0) if self.period_ids else False

    @api.constrains('date_start', 'date_stop')
    def _check_duration(self):
        for r in self:
            if r.date_stop < r.date_start:
                raise UserError(_("Error! The start date of the fiscal year must be before his end date."))

    @api.depends('date_start', 'date_stop')
    def _compute_dates_range(self):
        for rec in self:
            if rec.date_start:
                ds = fields.Datetime.from_string(rec.date_start)
                rec.start_datetime = du.start_of(ds, 'month')
            if rec.date_stop:
                de = fields.Datetime.from_string(rec.date_stop)
                rec.end_datetime = du.end_of(de, 'month')

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        """Modify _name_search method"""
        args = args or []
        domain = []
        if name:
            domain = ['|', ('code', '=ilike', name.split(' ')[0] + '%'), ('name', operator, name)]
            if operator in expression.NEGATIVE_TERM_OPERATORS:
                domain = ['&', '!'] + domain[1:]
        return self._search(expression.AND([domain, args]), limit=limit, access_rights_uid=name_get_uid)

    def _generate_period(self, interval=1):
        self.ensure_one()
        fy = self
        period_obj = self.env['account.period']
        ds = fy.date_start
        sequence = 1
        while ds < fy.date_stop:
            de = ds + relativedelta(months=interval, days=-1)
            if de > fy.date_stop:
                de = fy.date_stop
            period_obj.create({
                'name': 'Period of %s' % ds.strftime('%m/%Y'),
                'code': ds.strftime('%m-%Y'),
                'sequence': sequence,
                'date_start': ds,
                'date_stop': de,
                'fiscalyear_id': fy.id,
            })
            sequence += 1
            ds = ds + relativedelta(months=interval)
        # Generate quarter and half of year
        self._gen_quarter()
        self._gen_half_year()
        return True

    def _gen_quarter(self):
        self.ensure_one()
        year = self.date_start.year
        quarter_obj = self.env['fiscalyear.quarter']
        dt = de = self.date_start
        for q in range(4):
            step = q * 3 + 1
            dt = du.add(dt, month=step)
            dt = du.start_of(dt, 'quarter')
            de = du.end_of(dt, 'quarter')
            quarter_obj.create({
                'name': 'Quarter %s, %s' % (q + 1, year),
                'sequence': q + 1,
                'date_start': dt,
                'date_stop': de,
                'fiscalyear_id': self.id,
            })
        return True

    def _gen_half_year(self):
        self.ensure_one()
        year = self.date_start.year
        half_obj = self.env['fiscalyear.half']
        dt = self.date_start
        de = du.end_of(dt.replace(month=6), 'month')
        values = [
            {'name': 'First of Year, %s' % year,
             'sequence': 1,
             'date_start': dt,
             'date_stop': de,
             'fiscalyear_id': self.id,
             },
            {'name': 'Last of Year, %s' % year,
             'sequence': 2,
             'date_start': dt.replace(month=7),
             'date_stop': de.replace(month=12, day=31),
             'fiscalyear_id': self.id,
             }
        ]
        half_obj.create(values)
        return True

    def create_period(self):
        return self._generate_period(interval=1)

    def check_date(self, dt=None):
        if not dt:
            dt = fields.Date.context_today(self)
        company_id = self.env.user.company_id
        args = [('company_id', '=', company_id), ('date_start', '<=', dt), ('date_stop', '>=', dt)]
        res = self.search_count(args)
        return res > 0

    def action_re_open(self):
        self.write({'state': 'draft'})

    def action_close(self):
        self.ensure_one()
        for p in self.period_ids:
            if p.state != 'done':
                p.action_close()
        self.write({'state': 'done'})


class Period(models.Model):
    _name = "account.period"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Account period of fiscal year."
    _order = "date_start, sequence, id"

    name = fields.Char('Period Name', required=True, index=True)
    code = fields.Char('Code', required=True, index=True)
    sequence = fields.Integer('Sequence', default=1)
    company_id = fields.Many2one('res.company', 'Company', related='fiscalyear_id.company_id', store=True, readonly=True)
    date_start = fields.Date('Start Date', required=True)
    date_stop = fields.Date('End Date', required=True)
    fiscalyear_id = fields.Many2one('account.fiscalyear', 'Fiscal Year', required=True, index=True)
    start_datetime = fields.Datetime(compute='_compute_dates_range', store=True)
    end_datetime = fields.Datetime(compute='_compute_dates_range', store=True)

    stock_date = fields.Date('Date Close Stock', readonly=True)
    stock_state = fields.Selection([('draft', 'Open'), ('done', 'Closed')], 'Inventory State', readonly=True, tracking=True)
    cost_date = fields.Date('Date Close Cost', readonly=True)
    cost_state = fields.Selection([('draft', 'Open'), ('done', 'Closed')], 'Costing State', readonly=True, tracking=True)

    date_close = fields.Date('Close Date', readonly=True)
    state = fields.Selection([('draft', 'Future'), ('open', 'Open'), ('done', 'Closed')], 'State',
                             readonly=True, default='draft', tracking=True,
                             help="When monthly periods are created. The state is 'Draft'."
                                  " At the end of monthly period it is in 'Done' state.")

    _sql_constraints = [
        ('period_name_company_uniq', 'unique(name, company_id)', 'The name of the period must be unique per company!'),
    ]

    @api.constrains('date_start', 'date_stop')
    def _check_duration(self):
        for r in self:
            if r.date_stop < r.date_start:
                raise UserError(_("Error ! The duration of the Period(s) is/are invalid."))

    @api.constrains('date_start', 'date_stop')
    def _check_year_limit(self):
        for r in self:
            if r.fiscalyear_id.date_stop < r.date_stop or \
                    r.fiscalyear_id.date_stop < r.date_start or \
                    r.fiscalyear_id.date_start > r.date_start or \
                    r.fiscalyear_id.date_start > r.date_stop:
                raise ValidationError(_("Invalid period ! Some periods overlap or the date period is not in the scope of the fiscal year."))

    @api.depends('date_start', 'date_stop')
    def _compute_dates_range(self):
        for rec in self:
            if rec.date_start:
                ds = fields.Datetime.from_string(rec.date_start)
                rec.start_datetime = du.start_of(ds, 'month')
            if rec.date_stop:
                de = fields.Datetime.from_string(rec.date_stop)
                rec.end_datetime = du.end_of(de, 'month')

    def next(self, period, step):
        args = [('company_id', '=', period.company_id.id),
                ('fiscalyear_id', '=', period.fiscalyear_id.id),
                ('date_start', '<=', period.date_start)]
        ids = self.search(args)
        if len(ids) >= step:
            return ids[step - 1]
        return False

    def previous(self, period):
        pre_end_date = period.date_start + relativedelta(days=-1)
        args = [('company_id', '=', period.company_id.id),
                ('fiscalyear_id', '=', period.fiscalyear_id.id),
                ('date_stop', '<=', pre_end_date)]

        ids = self.search(args, order="date_start desc", limit=1)
        if ids:
            return ids[0]
        return False

    def check_date(self, dt=None):
        """Check date for stock transaction"""
        if not dt:
            dt = fields.Date.context_today(self)
        dt = fields.Datetime.from_string(dt).date()
        company_id = self.env.user.company_id.id
        args = [('company_id', '=', company_id), ('date_start', '<=', dt),
                ('date_stop', '>=', dt), ('stock_state', '=', 'draft')]
        ids = self.search(args)
        # if len(ids) == 0:
        #     raise ValidationError(_(
        #         "No period defined or the period is not opening for this date: %s !\n"
        #         "Please check again or create one.") % dt)
        return ids

    # def check_account_date(self, dt=None):
    #     """Check date for account transaction"""
        # if not dt:
        #     dt = fields.Date.context_today(self)
        # company_id = self.env.user.company_id.id
        # args = [('company_id', '=', company_id), ('date_start', '<=', dt),
        #         ('date_stop', '>=', dt), ('account_state', '=', 'draft')]
        # ids = self.search(args)
        # if len(ids) == 0:
        #     raise ValidationError(_(
        #         "No period defined or the period is not opening for this date: %s !\n"
        #         "Please check again or create one.") % dt)
        # return ids

    def is_previous_posted(self):
        """Check prior period is posted or not."""
        company_id = self.company_id and self.company_id.id or self.env.user.company_id.id
        args = [('company_id', '=', company_id), ('date_start', '<', self.date_start), ('state', '!=', 'done')]
        res = self.search_count(args)
        check = bool(res == 0)
        return check

    def name_get(self):
        """Modify name_get method"""
        if self._context.get('show_display'):
            return [(p.id, '%s - %s' % (p.code, p.name)) for p in self]
        else:
            return [(p.id, p.code) for p in self]

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        """Modify _name_search method"""
        args = args or []
        domain = []
        if name:
            domain = ['|', ('code', '=ilike', name.split(' - ')[0] + '%'), ('name', operator, name)]
            if operator in expression.NEGATIVE_TERM_OPERATORS:
                domain = ['&', '!'] + domain[1:]
        return self._search(expression.AND([domain, args]), limit=limit, access_rights_uid=name_get_uid)

    def action_stock_open(self):
        if self.fiscalyear_id.state == 'done':
            raise UserError(_("You can not open this inventory period when it's fiscal year is closed."))
        if self.state == 'done':
            raise UserError(_("You can not open this inventory period when it's period is closed."))
        # Check if cost state is 'done' >> re-open it.
        if self.cost_state == 'done':
            self.action_cost_open()
        self.write({'stock_state': 'draft', 'stock_date': False})

    def action_stock_close(self):
        self.write({'stock_state': 'done', 'stock_date': fields.Date.context_today(self)})
        # Check if cost state is not 'open' >> re-open it.
        if self.cost_state != 'open':
            self.action_cost_open()

    def action_cost_open(self):
        if self.fiscalyear_id.state == 'done':
            raise UserError(_("You can not open this costing period when it's fiscal year is closed."))
        if self.state == 'done':
            raise UserError(_("You can not open this costing period when it's period is closed."))
        self.write({'cost_state': 'draft', 'cost_date': False})

    def action_cost_close(self):
        if self.stock_state != 'done':
            raise UserError(_('You can not close costing period when transfer period is opening'))
        self.write({'cost_state': 'done', 'cost_date': fields.Date.context_today(self)})

    def action_open(self):
        if self.fiscalyear_id.state == 'done':
            raise UserError(_("You can not open this period when it's fiscal year is closed."))
        val = {'state': 'open', 'date_close': False}
        if self.state == 'draft':
            val.update({'stock_state': 'draft', 'cost_state': 'draft'})
        self.write(val)

    def action_close(self):
        # close all state
        val = {'stock_state': 'done', 'stock_date': fields.Date.context_today(self),
               'cost_state': 'done', 'cost_date': fields.Date.context_today(self),
               'state': 'done', 'date_close': fields.Date.context_today(self)}
        self.write(val)

    def get_domain(self, field_date):
        self.ensure_one()
        return [(field_date, '>=', self.start_datetime),
                (field_date, '<=', self.end_datetime)]


class FiscalYearQuarter(models.Model):
    _name = "fiscalyear.quarter"
    _description = "A Quarter of Fiscal Year"
    _order = "date_start, sequence, id"

    fiscalyear_id = fields.Many2one('account.fiscalyear', 'Fiscal Year', required=True, index=True)
    name = fields.Char('Quarter Name', required=True, index=True)
    sequence = fields.Integer('Quarter Number', default=1)
    date_start = fields.Date('Start Date')
    date_stop = fields.Date('End Date')
    start_datetime = fields.Datetime(compute='_compute_dates_range', store=True)
    end_datetime = fields.Datetime(compute='_compute_dates_range', store=True)

    @api.depends('date_start', 'date_stop')
    def _compute_dates_range(self):
        for rec in self:
            if rec.date_start:
                ds = fields.Datetime.from_string(rec.date_start)
                rec.start_datetime = du.start_of(ds, 'month')
            if rec.date_stop:
                de = fields.Datetime.from_string(rec.date_stop)
                rec.end_datetime = du.end_of(de, 'month')


class FiscalYearHalf(models.Model):
    _name = "fiscalyear.half"
    _description = "A Half of Fiscal Year"
    _order = "date_start, sequence, id"

    fiscalyear_id = fields.Many2one('account.fiscalyear', 'Fiscal Year', required=True, index=True)
    name = fields.Char('Half Year Name', required=True, index=True)
    sequence = fields.Integer('Half Number', default=1)
    date_start = fields.Date('Start Date')
    date_stop = fields.Date('End Date')
    start_datetime = fields.Datetime(compute='_compute_dates_range', store=True)
    end_datetime = fields.Datetime(compute='_compute_dates_range', store=True)

    @api.depends('date_start', 'date_stop')
    def _compute_dates_range(self):
        for rec in self:
            if rec.date_start:
                ds = fields.Datetime.from_string(rec.date_start)
                rec.start_datetime = du.start_of(ds, 'month')
            if rec.date_stop:
                de = fields.Datetime.from_string(rec.date_stop)
                rec.end_datetime = du.end_of(de, 'month')

