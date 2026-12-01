# Copyright 2026 Coder4web
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductTradeinGradePrice(models.Model):
    _name = "product.tradein.grade.price"
    _description = "Product Trade-In Grade Price"
    _order = "product_id, grade,  id desc"
    _rec_name = "product_id"

    product_id = fields.Many2one(
        comodel_name="product.product",
        required=True,
        domain="[('product_tmpl_id.product_tradein', '=', True)]",
        index=True,
    )
    grade = fields.Selection(
        selection=[
            ("a", "Grade A"),
            ("b", "Grade B"),
            ("c", "Grade C"),
            ("d", "Grade D"),
        ],
        required=True,
        index=True,
    )
    currency_id = fields.Many2one(
        comodel_name="res.currency",
        related="product_id.currency_id",
        readonly=True,
    )
    price = fields.Monetary(
        string="Base Price",
        currency_field="currency_id",
        required=True,
    )
    margin = fields.Float(
        string="Margin (%)",
        default=13.0,
        digits=(5, 2),
        help="Commission percentage deducted from the base price to "
        "calculate customer offer.",
    )
    offer_price = fields.Monetary(
        string="Customer Offer Price",
        currency_field="currency_id",
        compute="_compute_offer_price",
        store=True,
    )

    _sql_constraints = [
        (
            "unique_product_grade",
            "unique(product_id, grade)",
            "A trade-in price entry for this product and grade already exists.",
        ),
    ]

    @api.depends("price", "margin")
    def _compute_offer_price(self):
        for rec in self:
            base = rec.price or 0.0
            rec.offer_price = round(base - (base * (rec.margin / 100.0)), 2)

    @api.constrains("margin")
    def _check_margin(self):
        for rec in self:
            if rec.margin < 0.0 or rec.margin >= 100.0:
                raise ValidationError(_("Margin must be between 0% and 99.99%."))

    @api.model
    def _get_offer_price_domain(self, product, grade):
        """Hook method so downstream modules can extend the search domain
        (e.g., company_id).
        """
        return [
            ("product_id", "=", product.id),
            ("grade", "=", grade),
        ]

    @api.model
    def get_offer_price(self, product, grade):
        """Return net customer offer price for a product, grade."""
        if not (product and grade):
            return 0.0

        domain = self._get_offer_price_domain(product, grade)
        price_rec = self.search(domain, order="id desc", limit=1)
        return price_rec.offer_price if price_rec else 0.0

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
