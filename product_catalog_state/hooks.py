# Copyright 2026 ACSONE SA/NV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from openupgradelib import openupgrade


def pre_init_hook(env):
    fields_spec = [
        (
            "catalog_state",
            "product.template",
            "product_template",
            "selection",
            False,
            "product_catalog_state",
            "normal",
        ),
        (
            "catalog_state",
            "product.product",
            "product_product",
            "selection",
            False,
            "product_catalog_state",
            "normal",
        ),
    ]

    openupgrade.add_fields(env, fields_spec)
