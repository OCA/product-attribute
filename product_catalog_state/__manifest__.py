# Copyright 2026 ACSONE SA/NV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Product Catalog State",
    "summary": """This module allows to store the product state in its own catalog
    (at supplier side)""",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "author": "ACSONE SA/NV,Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/product-attribute",
    "depends": ["product"],
    "data": [
        "views/product_template.xml",
        "views/product_product.xml",
    ],
    "pre_init_hook": "pre_init_hook",
}
