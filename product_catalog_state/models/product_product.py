# Copyright 2026 ACSONE SA/NV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ProductProduct(models.Model):
    _inherit = "product.product"

    catalog_state = fields.Selection(
        selection=[
            ("normal", "Normal"),
            ("end_of_life", "End Of Life"),
            ("obsolete", "Obsolete"),
        ],
        default="normal",
        tracking=True,
    )
