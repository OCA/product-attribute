# Copyright 2026 glueckkanja AG
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    product_state_can_be_sold = fields.Boolean(
        compute="_compute_product_state_can_be_sold",
        string="State Allows Sale",
        store=True,
        help="Products without a state, or whose state allows sales, can be sold.",
    )

    @api.depends("product_state_id.can_be_sold")
    def _compute_product_state_can_be_sold(self):
        for template in self:
            template.product_state_can_be_sold = (
                not template.product_state_id or template.product_state_id.can_be_sold
            )
