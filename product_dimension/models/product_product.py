# Copyright 2015 ADHOC SA  (http://www.adhoc.com.ar)
# Copyright 2015-2016 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProductProduct(models.Model):
    _inherit = "product.product"

    product_length = fields.Float("length")
    product_height = fields.Float("height")
    product_width = fields.Float("width")
    dimensional_uom_id = fields.Many2one(
        "uom.uom",
        "Dimensional UoM",
        domain=lambda self: [
            (
                "id",
                "child_of",
                int(self.env.ref("uom.product_uom_meter").parent_path.split("/")[0]),
            )
        ],
        help="UoM for length, height, width",
    )
    volume = fields.Float(
        compute="_compute_volume",
        readonly=False,
        store=True,
    )

    @api.constrains("dimensional_uom_id")
    def _check_dimensional_uom_id(self):
        uom_meter = self.env.ref("uom.product_uom_meter")
        for product in self:
            if (
                product.dimensional_uom_id
                and not product.dimensional_uom_id._has_common_reference(uom_meter)
            ):
                raise ValidationError(
                    self.env._("Dimensional UoM must be a length unit of measure.")
                )

    @api.depends(
        "product_length", "product_height", "product_width", "dimensional_uom_id"
    )
    def _compute_volume(self):
        template_obj = self.env["product.template"]
        for product in self:
            product.volume = template_obj._calc_volume(
                product.product_length,
                product.product_height,
                product.product_width,
                product.dimensional_uom_id,
            )
