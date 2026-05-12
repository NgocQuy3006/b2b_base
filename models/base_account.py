# -*- coding: utf-8 -*-
# Author: Lã Tuấn Kiệt
# Copyright © 2017 B2B Technology
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.osv import expression
import logging


_logger = logging.getLogger(__name__)


B2B_DEFAULT_ACCOUNT_GROUPS = [
    {"code": "111", "name": "Tiền mặt"},
    {"code": "112", "name": "Tiền gửi ngân hàng"},
    {"code": "113", "name": "Tiền đang chuyển"},
    {"code": "121", "name": "Chứng khoán kinh doanh"},
    {"code": "128", "name": "Đầu tư nắm giữ đến ngày đáo hạn"},
    {"code": "131", "name": "Phải thu của khách hàng"},
    {"code": "133", "name": "Thuế GTGT được khấu trừ"},
    {"code": "136", "name": "Phải thu nội bộ"},
    {"code": "138", "name": "Phải thu khác"},
    {"code": "141", "name": "Tạm ứng"},
    {"code": "151", "name": "Hàng hóa mua đang đi trên đường"},
    {"code": "152", "name": "Nguyên liệu, vật liệu"},
    {"code": "153", "name": "Công cụ, dụng cụ"},
    {"code": "154", "name": "Chi phí sản xuất kinh doanh dở dang"},
    {"code": "155", "name": "Thành phẩm"},
    {"code": "156", "name": "Hàng hóa"},
    {"code": "157", "name": "Hàng gửi đi bán"},
    {"code": "158", "name": "Hàng hóa kho bảo thuế"},
    {"code": "161", "name": "Chi sự nghiệp"},
    {"code": "171", "name": "Giao dịch mua bán lại trái phiếu chính phủ"},
    {"code": "211", "name": "Tài sản cố định hữu hình"},
    {"code": "212", "name": "Tài sản cố định thuê tài chính"},
    {"code": "213", "name": "Tài sản cố định vô hình"},
    {"code": "214", "name": "Hao mòn TSCĐ"},
    {"code": "217", "name": "Bất động sản đầu tư"},
    {"code": "221", "name": "Đầu tư vào công ty con"},
    {"code": "222", "name": "Đầu tư vào công ty liên doanh, liên kết"},
    {"code": "228", "name": "Đầu tư khác"},
    {"code": "229", "name": "Dự phòng tổn thất tài sản"},
    {"code": "241", "name": "Xây dựng cơ bản dở dang"},
    {"code": "242", "name": "Chi phí trả trước"},
    {"code": "243", "name": "Tài sản thuế thu nhập hoãn lại"},
    {"code": "244", "name": "Cầm cố, thế chấp, ký quỹ, ký cược"},
    {"code": "331", "name": "Phải trả người bán"},
    {"code": "333", "name": "Thuế và các khoản phải nộp Nhà nước"},
    {"code": "3331", "name": "Thuế GTGT phải nộp"},
    {"code": "334", "name": "Phải trả người lao động"},
    {"code": "335", "name": "Chi phí phải trả"},
    {"code": "336", "name": "Phải trả nội bộ"},
    {"code": "337", "name": "Thanh toán theo tiến độ kế hoạch hợp đồng xây dựng"},
    {"code": "338", "name": "Phải trả, phải nộp khác"},
    {"code": "341", "name": "Vay và nợ thuê tài chính"},
    {"code": "343", "name": "Trái phiếu phát hành"},
    {"code": "344", "name": "Nhận ký quỹ, ký cược"},
    {"code": "347", "name": "Thuế thu nhập hoãn lại phải trả"},
    {"code": "352", "name": "Dự phòng phải trả"},
    {"code": "353", "name": "Quỹ khen thưởng, phúc lợi"},
    {"code": "356", "name": "Quỹ phát triển khoa học và công nghệ"},
    {"code": "357", "name": "Quỹ bình ổn giá"},
    {"code": "411", "name": "Vốn đầu tư chủ sở hữu"},
    {"code": "412", "name": "Chênh lệch đánh giá lại tài sản"},
    {"code": "413", "name": "Chênh lệnh tỉ giá hối đoái"},
    {"code": "414", "name": "Quỹ đầu tư phát triển"},
    {"code": "417", "name": "Quỹ hỗ trợ sắp xếp doanh nghiệp"},
    {"code": "418", "name": "Các quỹ khác thuộc vốn chủ sở hữu"},
    {"code": "419", "name": "Cổ phiếu quỹ"},
    {"code": "421", "name": "Lợi nhuận sau thuế chưa phân phối"},
    {"code": "441", "name": "Nguồn vốn đầu tư xây dựng cơ bản"},
    {"code": "461", "name": "Nguồn kinh phí sự nghiệp"},
    {"code": "466", "name": "Nguồn kinh phí đã hình thành TSCĐ"},
    {"code": "511", "name": "Doanh thu bán hàng và cung cấp dịch vụ"},
    {"code": "515", "name": "Doanh thu hoạt động tài chính khác"},
    {"code": "521", "name": "Các khoản giảm trừ doanh thu"},
    {"code": "611", "name": "Mua hàng"},
    {"code": "621", "name": "Chi phí nguyên liệu, vật liệu trực tiếp"},
    {"code": "622", "name": "Chi phí nhân công trực tiếp"},
    {"code": "623", "name": "Chi phí sử dụng máy thi công"},
    {"code": "627", "name": "Chi phí sản xuất chung"},
    {"code": "631", "name": "Giá thành sản xuất"},
    {"code": "632", "name": "Giá vốn hàng bán"},
    {"code": "635", "name": "Chi phí tài chính"},
    {"code": "641", "name": "Chi phí bán hàng"},
    {"code": "642", "name": "Chi phí quản lý doanh nghiệp"},
    {"code": "711", "name": "Thu nhập khác"},
    {"code": "811", "name": "Chi phí khác"},
    {"code": "821", "name": "Chi phí thuế thu nhập doanh nghiệp"},
    {"code": "911", "name": "Xác định kết quả kinh doanh"},
]


class AccountAccount(models.Model):
    _inherit = "account.account"
    

    # @api.depends("name", "code")
    # def name_get(self):
    #     """Modify and Override name_get method"""
    #     if self._context.get("show_display"):
    #         result = super(AccountAccount, self).name_get()
    #     else:
    #         result = [(coa.id, coa.code) for coa in self]
    #     return result

    # @api.model
    # def name_search(self, name="", args=None, operator="ilike", limit=100):
    #     """Modify name_search method"""
    #     ids = self._name_search(name, args, operator, limit=limit)
    #     return self.browse(ids).sudo().with_context({"show_display": 1}).name_get()


class AccountTax(models.Model):
    _inherit = "account.tax"

    symbol = fields.Char(
        "Symbol", size=32, help="Tax sign, usefull when printing or in some form view."
    )

    def name_get(self):
        """Modify and Override name_get method"""
        if self._context.get("show_display"):
            return [(tax.id, tax.display_name) for tax in self]
        else:
            res = []
            for tax in self:
                symbol = tax.symbol or tax.name
                res.append((tax.id, symbol))
            return res

    @api.model
    def _name_search(
        self, name, args=None, operator="ilike", limit=100, name_get_uid=None
    ):
        """Modify and Override _name_search method
        Returns a list of tuples containing id, name, as internally it is called {def name_get}
            result format: {[(id, name), (id, name), ...]}
        """
        args = args or []
        if operator == "ilike" and not (name or "").strip():
            domain = []
        else:
            terms = [
                [("symbol", operator, name)],
                [("description", operator, name)],
                [("name", operator, name)],
            ]
            domain = (
                expression.AND(terms)
                if operator in expression.NEGATIVE_TERM_OPERATORS
                else expression.OR(terms)
            )
        search_model = self.with_user(name_get_uid) if name_get_uid else self
        return search_model.search(expression.AND([domain, args]), limit=limit).ids

    @api.model
    def name_search(self, name="", args=None, operator="ilike", limit=100):
        """Modify name_search method"""
        ids = self._name_search(name, args, operator, limit=limit)
        return self.browse(ids).sudo().with_context({"show_display": 1}).name_get()


# Modify group for reporting
class AccountGroup(models.Model):
    _inherit = "account.group"

    code = fields.Char(
        size=64,
        compute="_compute_code",
        inverse="_inverse_code",
        store=True,
        readonly=False,
        index=True,
    )
    child_ids = fields.One2many("account.group", "parent_id", "Children Group")
    linked_account_ids = fields.Many2many(
        "account.account",
        compute="_compute_linked_account_ids",
        string="Accounts",
        help="Accounts matched from this group's code prefix in the selected company.",
    )

    @api.depends("code_prefix_start", "code_prefix_end")
    def _compute_code(self):
        for group in self:
            if (
                group.code_prefix_start
                and group.code_prefix_end
                and group.code_prefix_end != group.code_prefix_start
            ):
                group.code = f"{group.code_prefix_start}-{group.code_prefix_end}"
            else:
                group.code = group.code_prefix_start or group.code_prefix_end or False

    def _inverse_code(self):
        for group in self:
            if not group.code:
                continue
            start, separator, end = group.code.partition("-")
            start = start.strip()
            end = end.strip() if separator else start
            if start:
                group.code_prefix_start = start
                group.code_prefix_end = end or start

    @api.depends("code_prefix_start", "code_prefix_end", "company_id")
    def _compute_linked_account_ids(self):
        Account = self.env["account.account"]
        for group in self:
            if not group.company_id or not group.code_prefix_start:
                group.linked_account_ids = Account.browse()
                continue

            account_env = Account.with_company(group.company_id)
            domain = [("company_ids", "in", [group.company_id.id])]
            if group.code_prefix_end and group.code_prefix_end != group.code_prefix_start:
                domain += [
                    ("code", ">=", group.code_prefix_start),
                    ("code", "<=", group.code_prefix_end),
                ]
            else:
                domain.append(("code", "=like", f"{group.code_prefix_start}%"))
            group.linked_account_ids = account_env.search(domain, order="code")

    @api.onchange("code")
    def _onchange_code(self):
        self._inverse_code()

    def _b2b_sync_code_fields(self):
        for group in self:
            if not group.code_prefix_end:
                group.code_prefix_end = group.code_prefix_start
            if not group.code and group.code_prefix_start:
                if group.code_prefix_end and group.code_prefix_end != group.code_prefix_start:
                    group.code = f"{group.code_prefix_start}-{group.code_prefix_end}"
                else:
                    group.code = group.code_prefix_start

    @api.model
    def _b2b_ensure_default_groups(self):
        account_group_model = self.sudo()
        ir_model_data = self.env["ir.model.data"].sudo()
        company = self.env.company.root_id
        account_group_model.search([])._b2b_sync_code_fields()
        existing_groups = account_group_model.search([("company_id", "=", company.id)])

        for group_vals in B2B_DEFAULT_ACCOUNT_GROUPS:
            code = group_vals["code"]
            xml_name = f"vn_coa{code}"
            overlap_groups = existing_groups.filtered(
                lambda group: group.code_prefix_start
                and group.code_prefix_end
                and len(group.code_prefix_start) == len(code)
                and group.code_prefix_start <= code <= group.code_prefix_end
            )
            group = overlap_groups.filtered(
                lambda existing_group: existing_group.code_prefix_start == code
                and existing_group.code_prefix_end == code
            )[:1]
            vals = {
                "company_id": company.id,
                "code": code,
                "code_prefix_start": code,
                "code_prefix_end": code,
                "name": group_vals["name"],
            }

            if group:
                group.write(vals)
            elif overlap_groups:
                group = overlap_groups.sorted(key=lambda existing_group: existing_group.id)[:1]
                _logger.warning(
                    "Map XMLID b2b_base.%s to overlapping account group %s",
                    xml_name,
                    group.display_name,
                )
            else:
                group = account_group_model.create(vals)
                existing_groups |= group

            model_data_vals = {
                "module": "b2b_base",
                "name": xml_name,
                "model": "account.group",
                "res_id": group.id,
                "noupdate": True,
            }
            model_data = ir_model_data.search(
                [("module", "=", "b2b_base"), ("name", "=", xml_name)],
                limit=1,
            )
            if model_data:
                model_data.write(model_data_vals)
            else:
                ir_model_data.create(model_data_vals)

        account_group_model.search([])._b2b_sync_code_fields()


class AccountAccountTag(models.Model):
    _inherit = "account.account.tag"

    account_ids = fields.Many2many(
        "account.account",
        relation="account_account_account_tag",
        string="Accounts",
        help="Assigned accounts for custom reporting",
    )
    tax_ids = fields.Many2many(
        "account.tax",
        relation="account_tax_account_tag",
        string="Taxes",
        help="Assigned taxes for custom reporting",
    )


class AccountTaxGroup(models.Model):
    _inherit = "account.tax.group"

    tax_ids = fields.One2many(
        "account.tax", "tax_group_id", string="Taxes", help="Assigned taxes."
    )
