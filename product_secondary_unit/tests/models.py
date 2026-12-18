# Copyright 2021 Tecnativa - Sergio Teruel
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class SecondaryUnitFake(models.Model):
    _name = "secondary.unit.fake"
    _inherit = "product.secondary.unit.mixin"
    _description = "Secondary unit fake model for tests"
    _secondary_unit_fields = {
        "qty_field": "product_uom_qty",
        "uom_field": "product_uom_id",
    }

    name = fields.Char()
    product_id = fields.Many2one("product.product", "Product", readonly=True)
    product_uom_qty = fields.Float(
        store=True, readonly=False, compute="_compute_product_uom_qty", precompute=True
    )
    product_uom_id = fields.Many2one("uom.uom", string="Product Unit of Measure")

    @api.depends("secondary_uom_qty", "secondary_uom_id")
    def _compute_product_uom_qty(self):
        self._compute_helper_target_field_qty()

    @api.onchange("product_uom_id")
    def _onchange_product_uom(self):
        self._onchange_helper_product_uom_for_secondary()


class ProductTemplateFake(models.Model):
    _inherit = "product.template"  # pylint: disable=consider-merging-classes-inherited

    fake_secondary_uom_id = fields.Many2one(
        comodel_name="product.secondary.unit",
        compute="_compute_fake_secondary_uom_id",
        inverse="_inverse_fake_secondary_uom_id",
        store=True,
        readonly=False,
    )

    @api.depends(
        "product_variant_ids",
        "product_variant_ids.active",
        "product_variant_ids.fake_secondary_uom_id",
    )
    def _compute_fake_secondary_uom_id(self):
        self._compute_template_secondary_uom_field("fake_secondary_uom_id")

    def _inverse_fake_secondary_uom_id(self):
        self._inverse_template_secondary_uom_field("fake_secondary_uom_id")

    @api.onchange("fake_secondary_uom_id")
    def _onchange_fake_secondary_uom_id(self):
        return self._onchange_template_secondary_uom_field("fake_secondary_uom_id")

    def _get_template_secondary_uom_fields(self):
        return super()._get_template_secondary_uom_fields() + ["fake_secondary_uom_id"]


class ProductProductFake(models.Model):
    _inherit = "product.product"  # pylint: disable=consider-merging-classes-inherited

    fake_secondary_uom_id = fields.Many2one(comodel_name="product.secondary.unit")
