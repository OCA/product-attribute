# Copyright 2021 ACSONE SA/NV
# Copyright 2023 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.fields import Domain
from odoo.tools.safe_eval import datetime, safe_eval


class IrFilters(models.Model):
    _inherit = "ir.filters"

    partner_ids = fields.Many2many(
        comodel_name="res.partner",
        help="This field allow to relate a partner to a domain of products",
        default=lambda p: p.env.context.get("default_partner_ids"),
    )

    blacklist_product_ids = fields.Many2many(
        comodel_name="product.product",
        string="Restricted products",
        relation="assortment_product_blacklisted",
    )

    whitelist_product_ids = fields.Many2many(
        comodel_name="product.product",
        string="Allowed products",
        relation="assortment_product_whitelisted",
    )

    record_count = fields.Integer(compute="_compute_record_count")

    is_assortment = fields.Boolean(default=lambda x: x._get_default_is_assortment())
    partner_domain = fields.Text(default="[]", required=True)
    all_partner_ids = fields.Many2many(
        comodel_name="res.partner",
        compute="_compute_all_partner_ids",
        # Make it store=True because we will need this field to search by involved
        # partners
        store=True,
        relation="ir_filter_all_partner_rel",
        column1="filter_id",
        column2="partner_id",
    )
    apply_black_list_product_domain = fields.Boolean(
        string="Apply restricted product domain"
    )
    black_list_product_domain = fields.Text(
        string="Restricted product domain", default="[]", required=True
    )

    @api.model
    def _get_default_is_assortment(self):
        return self.env.context.get("product_assortment", False)

    @api.model
    def _update_assortment_default_values(self, vals_list):
        """
        If we create the filter through the assortment, we need to force
        model_id to product.product
        """
        product_assortment = self.env.context.get("product_assortment", False)
        if not product_assortment:
            return vals_list
        model = self.env.ref("product.model_product_product")
        for vals in vals_list:
            if not vals.get("model_id"):
                vals.update({"model_id": model.model})
        return vals_list

    @api.model_create_multi
    def create(self, vals_list):
        self._update_assortment_default_values(vals_list)
        records = super().create(vals_list)
        if any(vals.get("partner_domain") for vals in vals_list):
            self.env.transaction.invalidate_ormcache()
        return records

    @api.model
    @api.ormcache()
    def get_partner_domain_fields(self):
        field_set = set()
        for ir_filter in self.sudo().search([("is_assortment", "=", True)]):
            domain = ir_filter._get_eval_partner_domain()
            for item in domain:
                if isinstance(item, list | tuple) and isinstance(item[0], str):
                    field_set.add(item[0].split(".")[0])
        return field_set

    @api.depends("partner_ids", "partner_domain", "is_assortment")
    def _compute_all_partner_ids(self):
        """Summarize selected partners and partners from partner domain field"""
        for ir_filter in self.sudo():
            if not ir_filter.is_assortment:
                ir_filter.all_partner_ids = False
                continue
            if ir_filter.partner_domain and ir_filter._get_eval_partner_domain():
                ir_filter.all_partner_ids = (
                    self.env["res.partner"].search(ir_filter._get_eval_partner_domain())
                    + ir_filter.partner_ids
                )
            else:
                ir_filter.all_partner_ids = ir_filter.partner_ids

    def _get_eval_domain(self):
        res = super()._get_eval_domain()
        if self.apply_black_list_product_domain:
            black_list_domain = self._get_eval_black_list_domain()
            res = Domain.AND([~Domain(black_list_domain), Domain(res)])

        if self.whitelist_product_ids:
            result_domain = [("id", "in", self.whitelist_product_ids.ids)]
            res = Domain.OR([result_domain, Domain(res)])

        if self.blacklist_product_ids:
            result_domain = [("id", "not in", self.blacklist_product_ids.ids)]
            res = Domain.AND([result_domain, Domain(res)])

        return res

    def _get_eval_black_list_domain(self):
        self.ensure_one()
        return safe_eval(
            self.black_list_product_domain,
            {"datetime": datetime, "context_today": datetime.datetime.now},
        )

    def _get_eval_partner_domain(self):
        self.ensure_one()
        return safe_eval(
            self.partner_domain,
            {"datetime": datetime, "context_today": datetime.datetime.now},
        )

    def _compute_record_count(self):
        for record in self:
            # model_id may be unset on new records, skip count to prevent errors
            if not record.is_assortment or not record.model_id:
                record.record_count = 0
                continue
            domain = record._get_eval_domain()
            record.record_count = self.env[record.model_id].search_count(domain)

    @api.model
    def _get_action_domain(
        self, action_id=None, embedded_action_id=None, embedded_parent_res_id=None
    ):
        # tricky way to act on get_filter method to prevent returning
        # assortment in search view filters
        domain = super()._get_action_domain(
            action_id=action_id,
            embedded_action_id=embedded_action_id,
            embedded_parent_res_id=embedded_parent_res_id,
        )
        domain = Domain.AND([Domain([("is_assortment", "=", False)]), Domain(domain)])

        return domain

    def write(self, vals):
        res = super().write(vals)
        if "partner_ids" in vals or "partner_domain" in vals:
            self.env.transaction.invalidate_ormcache()
        return res

    def show_products(self):
        self.ensure_one()
        xmlid = "product.product_variant_action"
        action = self.env["ir.actions.act_window"]._for_xml_id(xmlid)
        action.update(
            {
                "domain": self._get_eval_domain(),
                "name": self.env._("Products"),
                "context": self.env.context,
                "target": "current",
            }
        )
        return action
