# Copyright 2022 Tecnativa - Ernesto Tejeda
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class PricelistSimulationLine(models.TransientModel):
    _name = "wizard.preview.pricelist.line"
    _description = "wizard - Preview Pricelist Line"

    simulation_id = fields.Many2one(
        comodel_name="wizard.preview.pricelist",
    )
    product_id = fields.Many2one(
        comodel_name="product.product",
        string="Product Variant",
        readonly=True,
    )
    pricelist_id = fields.Many2one(
        comodel_name="product.pricelist",
        readonly=True,
    )
    currency_id = fields.Many2one(
        comodel_name="res.currency",
        related="pricelist_id.currency_id",
        string="Currency",
        readonly=True,
    )
    price = fields.Monetary(
        string="Unit Price",
        readonly=True,
    )
