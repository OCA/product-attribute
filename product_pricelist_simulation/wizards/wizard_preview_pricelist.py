# Copyright 2022 Tecnativa - Ernesto Tejeda
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


from odoo import Command, api, fields, models


class PricelistSimulation(models.TransientModel):
    _name = "wizard.preview.pricelist"
    _description = "wizard - Preview Pricelist"

    @api.model
    def default_get(self, fields):
        vals = super().default_get(fields)
        if self.env.context.get("active_model") == "product.template":
            vals["template_id"] = self.env.context.get("active_id")
        else:
            active_id = self.env.context.get("active_id")
            product = self.env["product.product"].browse(active_id)
            vals["product_id"] = product.id
            vals["template_id"] = product.product_tmpl_id.id
        return vals

    template_id = fields.Many2one(
        comodel_name="product.template", string="Product Template", readonly=True
    )
    product_id = fields.Many2one(
        comodel_name="product.product",
        domain="[('product_tmpl_id', '=', template_id)]",
        string="Product Variant",
    )
    product_qty = fields.Float(string="Quantity", default=1, required=True)
    price_date = fields.Date(
        string="Date", default=fields.Date.context_today, required=True
    )
    line_ids = fields.One2many(
        string="Simulation Lines",
        comodel_name="wizard.preview.pricelist.line",
        inverse_name="simulation_id",
        compute="_compute_line_ids",
    )
    variant_count = fields.Integer(
        string="Variants Count", compute="_compute_variant_count"
    )

    @api.depends("template_id", "product_id", "product_qty", "price_date")
    def _compute_line_ids(self):
        pricelists = self.env["product.pricelist"].search(
            [("show_in_simulation", "=", True)],
        )
        for wizard in self:
            variants = wizard.product_id or wizard.template_id.product_variant_ids
            wizard.line_ids = [
                Command.create(
                    wizard._prepare_simulation_lines_vals(variant, pricelist)
                )
                for variant in variants
                for pricelist in pricelists
            ]

    def _prepare_simulation_lines_vals(self, variant, pricelist):
        price = pricelist._price_get(variant, self.product_qty, date=self.price_date)[
            pricelist.id
        ]
        return {
            "product_id": variant.id,
            "pricelist_id": pricelist.id,
            "price": price,
        }

    @api.depends("template_id")
    def _compute_variant_count(self):
        for wizard in self:
            wizard.variant_count = (
                1 if wizard.product_id else len(wizard.template_id.product_variant_ids)
            )
