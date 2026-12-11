# Copyright 2020 ForgeFlow S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import re

from odoo import api, fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    name = fields.Char(default=lambda self: self._default_name())

    @api.model
    def _get_sequence_policy(self):
        return (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param("product_lot_sequence.policy")
        )

    @api.model
    def _default_name(self):
        seq_policy = self._get_sequence_policy()
        if seq_policy != "product":
            return self.env["ir.sequence"].next_by_code("stock.lot.serial")
        return ""

    @api.model
    def _get_sequence_preview(self, sequence):
        sequence._get_number_next_actual()
        return sequence.get_next_char(sequence.number_next_actual)

    @api.model
    def _get_product_lot_sequence_preview(self, product):
        return self._get_sequence_preview(product.lot_sequence_id)

    @api.model
    def _increment_if_product_lot_sequence_preview(self, product_id, name):
        preview = False
        product = self.env["product.product"].browse(product_id)
        if product and product.lot_sequence_id:
            preview = self._get_product_lot_sequence_preview(product)
            if preview and bool(
                re.match(rf"^{re.escape(preview)}(?:[^a-zA-Z0-9]|$)", name)
            ):
                product.lot_sequence_id._next()

    @api.onchange("product_id")
    def onchange_product_id(self):
        seq_policy = self._get_sequence_policy()
        if (
            seq_policy == "product"
            and self.product_id
            and self.product_id.lot_sequence_id
        ):
            self.name = self._get_product_lot_sequence_preview(self.product_id)

    @api.model_create_multi
    def create(self, vals_list):
        seq_policy = self._get_sequence_policy()
        if seq_policy in ["product", "global"]:
            for lot_vals in vals_list:
                if "name" not in lot_vals:
                    if seq_policy == "product":
                        product = self.env["product.product"].browse(
                            lot_vals["product_id"]
                        )
                        if product and product.lot_sequence_id:
                            lot_vals["name"] = product.lot_sequence_id._next()
                    else:
                        lot_vals["name"] = self.env["ir.sequence"].next_by_code(
                            "stock.lot.serial"
                        )
                elif seq_policy == "product":
                    self._increment_if_product_lot_sequence_preview(
                        lot_vals["product_id"], lot_vals["name"]
                    )
        return super().create(vals_list)

    def write(self, vals):
        seq_policy = self._get_sequence_policy()
        if seq_policy == "product" and "name" in vals:
            self._increment_if_product_lot_sequence_preview(
                vals.get("product_id", self.product_id.id), vals["name"]
            )

        return super().write(vals)

    @api.model
    def _get_next_serial(self, company, product):
        if "force_next_serial" in self.env.context:
            return self.env.context.get("force_next_serial")
        seq_policy = self._get_sequence_policy()
        if seq_policy == "product":
            seq = product.lot_sequence_id
            if seq:
                return seq._next()
        elif seq_policy == "global":
            return self.env["ir.sequence"].next_by_code("stock.lot.serial")
        return super()._get_next_serial(company, product)
