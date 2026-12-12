# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    uom_ids = fields.Many2many(
        help="Packagings of all the variants of this product which can be used "
        "for sales",
    )

    @api.depends("product_variant_ids.active")
    def _compute_uom_ids(self):
        # COMPLETE OVERWRITE: the base module computes the packagings of all
        # the variants. The product holds the ones all its variants have,
        # archived ones included, and each variant its extra ones, as in Odoo
        # 19.3+.
        for template in self:
            template.uom_ids = template._get_shared_packaging_uoms()

    def _inverse_uom_ids(self):
        # COMPLETE OVERWRITE: the base module gives every variant all the
        # packagings of the product, which would undo the variant-specific
        # ones. Apply only the change instead: a packaging added to the product
        # goes to all its variants, a removed one leaves all of them, and the
        # extra packagings stay on the variants that have them.
        to_unlink = self.env["product.packaging"]
        to_create = []
        for template in self:
            variants = template.with_context(active_test=False).product_variant_ids
            shared_uoms = template._get_shared_packaging_uoms()
            removed_uoms = shared_uoms - template.uom_ids
            to_unlink |= variants.packaging_ids.filtered(
                lambda p, uoms=removed_uoms: p.uom_id in uoms
            )
            to_create += [
                {"product_id": variant.id, "uom_id": uom.id}
                for variant in variants
                for uom in template.uom_ids - variant.packaging_ids.uom_id
            ]
        to_unlink.unlink()
        self.env["product.packaging"].create(to_create)

    def _get_shared_packaging_uoms(self):
        """Return the units of the packagings all the variants have."""
        self.ensure_one()
        variants = self.with_context(active_test=False).product_variant_ids
        uoms = variants[:1].packaging_ids.uom_id
        for variant in variants[1:]:
            uoms &= variant.packaging_ids.uom_id
        return uoms

    def _create_variant_ids(self):
        # OVERRIDE: the variants that replace others, for instance when an
        # attribute is added, keep their extra packagings, as in Odoo 19.3+.
        variants = self.with_context(active_test=False).product_variant_ids
        extra_uoms = [
            (
                variant.product_tmpl_id,
                variant.product_template_attribute_value_ids,
                uoms,
            )
            for variant in variants
            if (uoms := variant.extra_uom_ids)
        ]
        res = super()._create_variant_ids()
        new_variants = self.with_context(active_test=False).product_variant_ids
        for variant in new_variants - variants:
            for template, values, uoms in extra_uoms:
                if (
                    template == variant.product_tmpl_id
                    and values <= variant.product_template_attribute_value_ids
                ):
                    variant.extra_uom_ids |= uoms
        return res

    def _get_available_uoms(self):
        # OVERRIDE: the packagings of all the active variants, not only the
        # shared ones. Odoo 19.0 asks the product, not the variant, whether it
        # can be sold in several units and in which ones, e.g. in the product
        # configurator, on the product page and in the cart. Odoo 19.3+ asks
        # the variant.
        variants = self.with_context(active_test=True).product_variant_ids
        return super()._get_available_uoms() | variants.uom_ids
