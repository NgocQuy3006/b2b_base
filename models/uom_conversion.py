# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).


import math
from odoo import api, fields, tools, models, _
from odoo.exceptions import UserError, ValidationError


class UoM(models.Model):
    _inherit = "uom.uom"

    precision = fields.Integer(compute="_compute_precision", store=True)

    @api.depends("rounding")
    def _compute_precision(self):
        for uom in self:
            if 0 < uom.rounding < 1:
                uom.precision = int(math.ceil(math.log10(1 / uom.rounding)))
            else:
                uom.precision = 0

    def _compute_quantity(
        self, qty, to_unit, round=True, rounding_method="UP", raise_if_failure=True
    ):
        """OVERRIDE
        Convert the given quantity from the current UoM `self` into a given one
            :param qty: the quantity to convert
            :param to_unit: the destination UoM record (uom.uom)
            :param raise_if_failure: only if the conversion is not possible
                - if true, raise an exception if the conversion is not possible (different UoM category),
                - otherwise, return the initial quantity
        """
        if not self:
            return qty
        self.ensure_one()
        if not to_unit or self == to_unit or self._has_common_reference(to_unit):
            return super(UoM, self)._compute_quantity(
                qty=qty,
                to_unit=to_unit,
                round=round,
                rounding_method=rounding_method,
                raise_if_failure=raise_if_failure,
            )
        if self.env.context.get("force_product"):
            product = self.env.context.get("force_product")
            # Get self uom conversion factor
            domain = [
                ("product_tmpl_id", "=", product.product_tmpl_id.id),
                ("uom_id", "=", self.id),
            ]
            conversion = self.env["uom.conversion"].search(domain, limit=1)
            amount = qty * conversion.factor
            # Get to uom conversion factor
            domain = [
                ("product_tmpl_id", "=", product.product_tmpl_id.id),
                ("uom_id", "=", to_unit.id),
            ]
            conversion = self.env["uom.conversion"].search(domain, limit=1)
            if conversion.factor != 0:
                amount = amount / conversion.factor
            else:
                amount = amount
            if round:
                amount = tools.float_round(
                    amount,
                    precision_rounding=to_unit.rounding,
                    rounding_method=rounding_method,
                )
            return amount

        if raise_if_failure:
            raise UserError(
                _(
                    "Conversion from unit %s to %s is not possible without force_product context."
                )
                % (self.display_name, to_unit.display_name if to_unit else "/")
            )
        return qty

    def _compute_price(self, price, to_unit):
        """OVERRIDE"""
        self.ensure_one()
        if not self or not price or not to_unit or self == to_unit:
            return price

        if self._has_common_reference(to_unit):
            return super(UoM, self)._compute_price(price, to_unit)

        if self.env.context.get("force_product"):
            product = self.env.context.get("force_product")
            # Get self uom conversion factor
            domain = [
                ("product_tmpl_id", "=", product.product_tmpl_id.id),
                ("uom_id", "=", self.id),
            ]
            conversion = self.env["uom.conversion"].search(domain, limit=1)
            amount = price / conversion.factor
            # Get to uom conversion factor
            domain = [
                ("product_tmpl_id", "=", product.product_tmpl_id.id),
                ("uom_id", "=", to_unit.id),
            ]
            conversion = self.env["uom.conversion"].search(domain, limit=1)
            amount = amount * conversion.factor
            return amount

        return price


class UomConversion(models.Model):
    _name = "uom.conversion"
    _description = "Product multi uom conversion"
    _order = "product_tmpl_id, id"

    """
    This's a model used to define multi uom for a product with conversion from
    this uom to product.uom
    Ex: We have a product name is 'Pepsi lon 330ml' with uom is 'Can'
        We want to set this product with uom 'Box 24', we set that
        - uom_id = Box 24
        - factor = 24
        - primary_uom_id = Can
        => 1 * Box 24 = 24 * Can
    """

    name = fields.Char(string="Dimension Spec", required=True, index=True)
    product_tmpl_id = fields.Many2one(
        "product.template",
        "Product Template",
        required=True,
        index=True,
        auto_join=True,
    )
    uom_id = fields.Many2one(
        "uom.uom",
        string="Main UoM",
        required=True,
        help="Main unit of measure used for purchase or sale.",
    )
    factor = fields.Float("Conversion", default=1.0, digits=0, required=True)
    primary_uom_id = fields.Many2one(related="product_tmpl_id.uom_id", store=True)
    volume = fields.Float("Volume", digits="Volume")
    weight = fields.Float("Weight", digits="Stock Weight")
    is_system = fields.Boolean(string="Default System", default=False)
    active = fields.Boolean(
        "Active",
        default=True,
        help="Uncheck the active field to disable a uom conversion without deleting it.",
    )

    _sql_constraints = [
        (
            "conversion_ratio_gt_zero",
            "CHECK (factor > 0)",
            "The conversion ratio for a unit of measure must be greater than 0!",
        )
    ]

    @api.constrains("product_tmpl_id", "uom_id", "active")
    def _check_unique_key(self):
        """Force the existence of only one Main UoM per Product UoM Conversion"""
        self.env.flush_all()  # ✅ flush toàn bộ model trước khi query SQL
        for conversion in self:
            if not conversion.active:
                continue
            if (
                not conversion.is_system
                and conversion.uom_id
                and conversion.product_tmpl_id
                and conversion.uom_id == conversion.product_tmpl_id.uom_id
            ):
                raise ValidationError(_("The main uom must be difference primary uom."))
            if conversion.id and conversion.product_tmpl_id and conversion.uom_id:
                self._cr.execute(
                    """
                    SELECT count(*) AS uom_count FROM uom_conversion
                    WHERE active AND product_tmpl_id = %s AND uom_id = %s AND id != %s
                """,
                    (
                        conversion.product_tmpl_id.id,
                        conversion.uom_id.id,
                        conversion.id,
                    ),
                )
                uom_data = self._cr.dictfetchone()
                if uom_data["uom_count"] > 1:
                    raise ValidationError(
                        _("Product uom conversion should only have one define.")
                    )

    def init(self):
        """
        Ensure there is at most one active uom conversion for each template.
        """
        templates = self.env["product.template"].search([])
        vals_list = []
        for tempt in templates:
            is_created = self.env["uom.conversion"].search_count(
                [("product_tmpl_id", "=", tempt.id), ("uom_id", "=", tempt.uom_id.id)]
            )
            if not is_created:
                vals_list.append(
                    {
                        "name": "Base of {}".format(tempt.uom_id.name),
                        "product_tmpl_id": tempt.id,
                        "uom_id": tempt.uom_id.id,
                        "volume": tempt.volume,
                        "weight": tempt.weight,
                        "is_system": True,
                        "active": True if tempt.active else False,
                    }
                )

        if vals_list:
            self.env["uom.conversion"].create(vals_list)

    @api.onchange("uom_id", "factor")
    def _onchange_uom(self):
        if self.uom_id and self.product_tmpl_id and self.factor:
            self.weight = self.product_tmpl_id.weight * self.factor
            self.volume = self.product_tmpl_id.volume * self.factor

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if "is_system" not in values:
                values["is_system"] = False
            if "active" not in values:
                values["active"] = True
            if (
                "product_tmpl_id" in values
                and "factor" in values
                and ("weight" not in values or "volume" not in values)
            ):
                template = self.env["product.template"].browse(
                    values["product_tmpl_id"]
                )
                values["weight"] = template.weight * values["factor"]
                values["volume"] = template.volume * values["factor"]

        return super(UomConversion, self).create(vals_list)

    def unlink(self):
        for uc in self:
            # Check from purchase order line
            check_count = self.env["purchase.order.line"].search_count(
                [("conversion_id", "in", self.ids)]
            )
            if check_count:
                raise UserError(
                    _(
                        "You cannot delete this UoM Conversion as it is used by purchase order. You should rather archive it."
                    )
                )
            # Check from sale order line
            check_count = self.env["sale.order.line"].search_count(
                [("conversion_id", "in", self.ids)]
            )
            if check_count:
                raise UserError(
                    _(
                        "You cannot delete this UoM Conversion as it is used by sale order. You should rather archive it."
                    )
                )
            # Check from stock move
            domain = [
                ("product_tmpl_id", "=", uc.product_tmpl_id.id),
                ("product_uom", "=", uc.uom_id.id),
            ]
            check_count = self.env["stock.move"].search_count(domain)
            if check_count:
                raise UserError(
                    _(
                        "You cannot delete this UoM Conversion as it is used by stock move. You should rather archive it."
                    )
                )

        return super(UomConversion, self).unlink()

    def _compute_quantity(self, qty, round=True, rounding_method="UP"):
        """Convert the given quantity from the this product uom to primary uom
        :param qty: the quantity to convert
        """
        if not self:
            return qty

        self.ensure_one()
        to_unit = self.primary_uom_id
        amount = qty * self.factor
        if round:
            amount = tools.float_round(
                amount,
                precision_rounding=to_unit.rounding,
                rounding_method=rounding_method,
            )

        return amount

    def _compute_price(self, price):
        """Convert the given price from this product uom to primary uom
        :param price: the price to convert
        """
        if not self or not price:
            return price

        self.ensure_one()
        amount = price * self.factor
        return amount
