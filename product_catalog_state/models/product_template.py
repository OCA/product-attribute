# Copyright 2026 ACSONE SA/NV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    catalog_state = fields.Selection(
        selection=[
            ("normal", "Normal"),
            ("end_of_life", "End Of Life"),
            ("obsolete", "Obsolete"),
        ],
        compute="_compute_catalog_state",
        inverse="_inverse_catalog_state",
        store=True,
        tracking=True,
    )

    def _inverse_catalog_state(self):
        self._set_product_variant_field("catalog_state")

    @api.depends("product_variant_ids.catalog_state")
    def _compute_catalog_state(self):
        self._compute_template_field_from_variant_field("catalog_state")
