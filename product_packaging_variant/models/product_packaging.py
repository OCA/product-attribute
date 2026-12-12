# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class ProductPackaging(models.Model):
    _inherit = "product.packaging"

    @api.model_create_multi
    def create(self, vals_list):
        # OVERRIDE: do not add the packagings to the other variants.
        packagings = super(
            ProductPackaging, self.with_context(sync_product_packagings=False)
        ).create(vals_list)
        return packagings.with_env(self.env)

    def write(self, vals):
        # OVERRIDE: do not change the packagings of the other variants.
        return super(
            ProductPackaging, self.with_context(sync_product_packagings=False)
        ).write(vals)

    def unlink(self):
        # OVERRIDE: do not remove the packagings of the other variants.
        return super(
            ProductPackaging, self.with_context(sync_product_packagings=False)
        ).unlink()
