# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import logging

from odoo import tools, models, _

_logger = logging.getLogger(__name__)

try:
    from num2words import num2words
except ImportError:
    _logger.warning("The num2words python library is not installed, amount-to-text features won't be fully available.")
    num2words = None


def amount2words(amount, lang='en', currency='$'):
    """
    Convert the amount number to word of number with currency symbol.
    :param amount: the number want convert to words
    :param lang: the code of language setting
    :param currency: the currency symbol
    :return: string
    ex: amount2words(1298, 'vi_VN', 'VND')
    """
    if num2words is None:
        logging.getLogger(__name__).warning("The library 'num2words' is missing, cannot render textual amounts.")
        return ""
    words = tools.ustr("{amount} {symbol}").format(
        amount=num2words(amount, lang=lang),
        symbol=currency
    )
    return words


class Currency(models.Model):
    _inherit = "res.currency"

    def amount_to_text(self, amount):
        """OVERRIDED"""
        self.ensure_one()

        def _num2words(number, lang):
            try:
                return num2words(number, lang=lang).title()
            except NotImplementedError:
                return num2words(number, lang='en').title()

        if num2words is None:
            logging.getLogger(__name__).warning("The library 'num2words' is missing, cannot render textual amounts.")
            return ""

        formatted = "%.{0}f".format(self.decimal_places) % amount
        parts = formatted.partition('.')
        integer_value = int(parts[0])
        fractional_value = int(parts[2] or 0)

        lang_code = self.env.context.get('lang') or self.env.user.lang
        lang = self.env['res.lang'].with_context(active_test=False).search([('code', '=', lang_code)])
        amount_words = tools.ustr('{amt_value} {amt_word}').format(
            amt_value=_num2words(integer_value, lang=lang.code),
            amt_word=self.currency_unit_label,
        )
        if not self.is_zero(amount - integer_value):
            amount_words += ' ' + _('and') + tools.ustr(' {amt_value} {amt_word}').format(
                amt_value=_num2words(fractional_value, lang=lang.code),
                amt_word=self.currency_subunit_label,
            )
        return amount_words

    def amount_2_text_vn(self, amount):
        self.ensure_one()
        lang = 'vi_VN'
        word_amount = amount2words(amount, lang, self.currency_unit_label)
        word_amount = word_amount[0].upper()+word_amount[1:].lower()
        return word_amount

