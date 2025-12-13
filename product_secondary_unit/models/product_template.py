# Copyright 2018 Tecnativa - Sergio Teruel
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    secondary_uom_ids = fields.One2many(
        comodel_name="product.secondary.unit",
        inverse_name="product_tmpl_id",
        string="Secondary Unit of Measure",
        help="Default Secondary Unit of Measure.",
        context={"active_test": False},
    )

    @api.model
    def _get_default_secondary_uom(self):
        return (
            self.secondary_uom_ids
            and self.secondary_uom_ids[0]
            or self.secondary_uom_ids
        )

    def _get_template_secondary_uom_variants(self):
        """Return the variants a template secondary UoM field mirrors."""
        self.ensure_one()
        # An archived template only has archived variants
        return (
            self.product_variant_ids
            or self.with_context(active_test=False).product_variant_ids
        )

    def _compute_template_secondary_uom_field(self, fname):
        """Helper to sync a template secondary UoM field from its variants.

        Can be used in modules depending on product_secondary_unit to implement
        compute methods for secondary UoM fields on product.template, depending
        on ``product_variant_ids``, ``product_variant_ids.active`` and
        ``product_variant_ids.<fname>``.

        The template field shows the variants' value when they all share one,
        and is empty otherwise.

        :param str fname: name of the secondary UoM field to compute
        """
        for template in self:
            secondary_uom = template._get_template_secondary_uom_variants()[fname]
            template[fname] = secondary_uom if len(secondary_uom) == 1 else False

    def _inverse_template_secondary_uom_field(self, fname):
        """Helper to propagate a template secondary UoM field to its variants.

        Can be used in modules depending on product_secondary_unit to implement
        inverse methods for secondary UoM fields on product.template.

        The template value is written to every variant, archived ones included,
        so reactivated variants keep it. Use
        :meth:`_onchange_template_secondary_uom_field` to warn the user before
        overwriting variants that hold diverging values.

        :param str fname: name of the secondary UoM field to propagate
        """
        for template in self:
            template.with_context(active_test=False).product_variant_ids[fname] = (
                template[fname]
            )

    def _onchange_template_secondary_uom_field(self, fname):
        """Helper to warn that variants with distinct values will be overwritten.

        Can be used in modules depending on product_secondary_unit to implement
        onchange methods for secondary UoM fields on product.template.

        :param str fname: name of the secondary UoM field being set
        :return: an onchange warning, or None when variants do not diverge
        """
        self.ensure_one()
        # Archived variants are written too
        variant_values = self.with_context(active_test=False).product_variant_ids[fname]
        if len(variant_values) <= 1:
            return None
        return {
            "warning": {
                "title": self.env._("Warning"),
                "message": self.env._(
                    "Product variants have distinct secondary units:"
                    "\n{secondary_uom}\n"
                    "All variants will be written with the new secondary unit."
                ).format(secondary_uom="\n".join(variant_values.mapped("name"))),
            }
        }

    def _get_template_secondary_uom_fields(self):
        """Return the names of the template secondary UoM fields mirrored on
        the variants.

        Modules depending on product_secondary_unit extend it with the field
        they declare on both product.template and product.product.
        """
        return []
