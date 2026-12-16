# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import fields, models

PRICE_DISPLAY_SELECTION = [
    ("primary", "Primary Unit Price Only"),
    ("secondary", "Prioritize Secondary Unit Price"),
    ("both", "Both Primary and Secondary Unit Prices"),
]


class ResCompany(models.Model):
    _inherit = "res.company"

    # Shared by sale, purchase and invoice reports; kept here rather than in
    # the sale/purchase glue modules so that
    # account_move_secondary_unit_report_config does not have to depend on them.
    secondary_uom_price_display_sale = fields.Selection(
        selection=PRICE_DISPLAY_SELECTION,
        string="Secondary Unit Price Display (Sales)",
        default="primary",
        required=True,
    )
    secondary_uom_price_display_purchase = fields.Selection(
        selection=PRICE_DISPLAY_SELECTION,
        string="Secondary Unit Price Display (Purchase)",
        default="primary",
        required=True,
    )
    hide_secondary_uom_column_sale = fields.Boolean(
        string="Hide Secondary Qty Column (Sales)",
    )
    hide_secondary_uom_column_purchase = fields.Boolean(
        string="Hide Secondary Qty Column (Purchase)",
    )
