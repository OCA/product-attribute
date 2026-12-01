# Copyright 2026 Coder4web
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    tradein_product = fields.Boolean(string="Is Trade-In Product", default=False)
    tradein_grade_price_ids = fields.One2many(
        comodel_name="product.tradein.grade.price",
        inverse_name="product_id",
        compute="_compute_tradein_grade_price_ids",
        inverse="_inverse_tradein_grade_price_ids",
        string="Trade-In Grade Prices",
    )

    def _compute_tradein_grade_price_ids(self):
        PriceModel = self.env["product.tradein.grade.price"]
        for tmpl in self:
            variants = tmpl.product_variant_ids
            tmpl.tradein_grade_price_ids = (
                PriceModel.search([("product_id", "in", variants.ids)])
                if variants
                else False
            )

    def _inverse_tradein_grade_price_ids(self):
        for tmpl in self:
            default_variant = tmpl.product_variant_id or (
                tmpl.product_variant_ids[:1] if tmpl.product_variant_ids else False
            )
            for line in tmpl.tradein_grade_price_ids:
                if not line.product_id and default_variant:
                    line.product_id = default_variant

    def action_generate_tradein_grades(self):
        PriceModel = self.env["product.tradein.grade.price"]
        grades = ["a", "b", "c", "d"]

        for tmpl in self:
            variant = tmpl.product_variant_id or (
                tmpl.product_variant_ids[:1] if tmpl.product_variant_ids else False
            )
            if not variant:
                raise UserError(
                    _(
                        "No product variant found for %s to assign "
                        "trade-in grade prices.",
                        tmpl.display_name,
                    )
                )

            existing_grades = set(
                PriceModel.search([("product_id", "=", variant.id)]).mapped("grade")
            )
            vals_list = [
                {
                    "product_id": variant.id,
                    "grade": code,
                    "price": 0.0,
                }
                for code in grades
                if code not in existing_grades
            ]
            if vals_list:
                PriceModel.create(vals_list)

        return True

    @api.constrains("product_id", "grade")
    def _check_unique_product_grade(self):
        for rec in self:
            if not (rec.product_id and rec.grade):
                continue
            duplicate = self.search(
                [
                    ("id", "!=", rec.id),
                    ("product_id", "=", rec.product_id.id),
                    ("grade", "=", rec.grade),
                ],
                limit=1,
            )
            if duplicate:
                raise ValidationError(
                    _(
                        "Grade %(grade)s is already configured for " "%(product)s.",
                        grade=rec.grade.upper(),
                        product=rec.product_id.display_name,
                    )
                )
