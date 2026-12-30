# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

from odoo.addons.product_packaging_variant.hooks import split_packagings


@openupgrade.migrate()
def migrate(env, version):
    # The packagings of a product were those of all its active variants. They
    # become the ones all its variants have, and each variant gets the others
    # as extra packagings. Odoo does not recompute the stored packagings of the
    # products by itself, and computed the new extra packagings of the
    # variants from them: recompute both.
    split_packagings(env)
