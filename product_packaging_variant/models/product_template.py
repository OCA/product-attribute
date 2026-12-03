# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    @api.depends("product_variant_ids.active")
    def _compute_uom_ids(self):
        # OVERRIDE: the product shows the packagings of its active variants,
        # which now differ from one variant to the other: archiving or
        # restoring a variant changes them.
        return super()._compute_uom_ids()

    def _inverse_uom_ids(self):
        # COMPLETE OVERWRITE: the base module gives every variant all the
        # packagings of the product, which would undo the variant-specific
        # ones. Apply only the change instead: a packaging added to the product
        # goes to all its variants, a removed one leaves all of them, and the
        # others stay on the variants that have them.
        self.product_variant_ids._remove_orphan_packagings()
        to_create = []
        for template in self:
            variants = template.product_variant_ids
            added_uoms = template.uom_ids - variants.packaging_ids.uom_id
            to_create += [
                {"product_id": variant.id, "uom_id": uom.id}
                for uom in added_uoms
                for variant in variants
            ]
        self.env["product.packaging"].create(to_create)
