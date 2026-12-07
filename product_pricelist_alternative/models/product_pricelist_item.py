# Copyright 2024 Camptocamp (<https://www.camptocamp.com>).
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PricelistItem(models.Model):
    _inherit = "product.pricelist.item"

    alternative_pricelist_policy = fields.Selection(
        selection=[
            ("use_lower_price", "Use lower price"),
            ("ignore", "Ignore alternatives"),
        ],
        default="use_lower_price",
        required=True,
    )

    def _compute_base_price(self, product, quantity, uom, **kwargs):
        # OVERRIDE: to skip the alternative pricelist computation to avoid
        # leaking alternative promotional prices into base formula computations.
        item = self
        if self.base == "pricelist" and self.base_pricelist_id:
            item = self.with_context(skip_alternative_pricelist=True)
            # In 20.0, _resolve_applicable_rule_and_price pre-computes
            # `base_prices` before `_compute_base_price` runs (without
            # `skip_alternative_pricelist`). Drop it so super() recomputes.
            kwargs.pop("base_prices", None)
        return super(PricelistItem, item)._compute_base_price(
            product, quantity, uom, **kwargs
        )

    @api.constrains("base")
    def _check_pricelist_alternative_items_based_on_other_pricelist(self):
        """Alternative pricelists can not contain items based on other pricelist"""
        for item in self:
            if (
                item.compute_price in ("discount", "markup")
                and item.base == "pricelist"
                and item.pricelist_id.is_alternative_to_pricelist_count
            ):
                raise ValidationError(
                    self.env._(
                        "It is not possible to encode this price rule. "
                        "Formulas based on another pricelist "
                        "are not allowed on alternative pricelists. "
                        "Please change to another type of price computation."
                    )
                )
