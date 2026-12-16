# Copyright 2015 ADHOC SA  (http://www.adhoc.com.ar)
# Copyright 2015-2016 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    # Define all the related fields in product.template with 'readonly=False'
    # to be able to modify the values from product.template.
    dimensional_uom_id = fields.Many2one(
        "uom.uom",
        "Dimensional UoM",
        default=lambda self: self.env.ref("uom.product_uom_meter"),
        domain=lambda self: [
            (
                "id",
                "child_of",
                int(self.env.ref("uom.product_uom_meter").parent_path.split("/")[0]),
            )
        ],
        compute="_compute_dimensional_uom_id",
        inverse="_inverse_dimensional_uom_id",
        store=True,
        help="UoM for length, height, width",
        readonly=False,
    )
    product_length = fields.Float(
        related="product_variant_ids.product_length", readonly=False
    )
    product_height = fields.Float(
        related="product_variant_ids.product_height", readonly=False
    )
    product_width = fields.Float(
        related="product_variant_ids.product_width", readonly=False
    )

    @api.constrains("dimensional_uom_id")
    def _check_dimensional_uom_id(self):
        uom_meter = self.env.ref("uom.product_uom_meter")
        for template in self:
            if (
                template.dimensional_uom_id
                and not template.dimensional_uom_id._has_common_reference(uom_meter)
            ):
                raise ValidationError(
                    self.env._("Dimensional UoM must be a length unit of measure.")
                )

    @api.model
    def _calc_volume(self, product_length, product_height, product_width, uom_id):
        volume = 0
        if product_length and product_height and product_width and uom_id:
            length_m = self.convert_to_meters(product_length, uom_id)
            height_m = self.convert_to_meters(product_height, uom_id)
            width_m = self.convert_to_meters(product_width, uom_id)
            volume = length_m * height_m * width_m
            volume_uom = self._get_volume_uom_id_from_ir_config_parameter()
            uom_cubic_meter = self.env.ref("uom.product_uom_cubic_meter")
            if volume_uom != uom_cubic_meter:
                volume = uom_cubic_meter._compute_quantity(
                    volume, volume_uom, round=False
                )

        return volume

    @api.depends("product_variant_ids.dimensional_uom_id")
    def _compute_dimensional_uom_id(self):
        self._compute_template_field_from_variant_field("dimensional_uom_id")

    def _inverse_dimensional_uom_id(self):
        self._set_product_variant_field("dimensional_uom_id")

    @api.depends(
        "product_variant_ids.volume",
        "product_length",
        "product_height",
        "product_width",
        "dimensional_uom_id",
    )
    def _compute_volume(self):
        res = super()._compute_volume()
        for template in self:
            if not template.with_context(active_test=False).product_variant_ids:
                template.volume = template._calc_volume(
                    template.product_length,
                    template.product_height,
                    template.product_width,
                    template.dimensional_uom_id,
                )
        return res

    def convert_to_meters(self, measure, dimensional_uom):
        uom_meters = self.env.ref("uom.product_uom_meter")

        return dimensional_uom._compute_quantity(
            qty=measure,
            to_unit=uom_meters,
            round=False,
        )

    def _prepare_variant_values(self, combination):
        """
        As variant is created inside template create() method and as
        template fields values are flushed after _create_variant_ids(),
        we catch the variant values preparation to update them
        """
        res = super()._prepare_variant_values(combination)
        if self.product_length:
            res.update({"product_length": self.product_length})
        if self.product_height:
            res.update({"product_height": self.product_height})
        if self.product_width:
            res.update({"product_width": self.product_width})
        if self.dimensional_uom_id:
            res.update({"dimensional_uom_id": self.dimensional_uom_id.id})
        return res
