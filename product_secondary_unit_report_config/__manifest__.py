# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Product Secondary Unit Report Config",
    "summary": "Configure how secondary units are presented in reports",
    "version": "18.0.1.0.0",
    "category": "Product",
    "license": "AGPL-3",
    "website": "https://github.com/OCA/product-attribute",
    "author": "Quartile, Odoo Community Association (OCA)",
    "depends": ["product_secondary_unit"],
    "data": [
        "security/product_secondary_unit_report_config_groups.xml",
        "views/res_config_settings_views.xml",
    ],
    "maintainers": ["yostashiro", "aungkokolin1997"],
    "installable": True,
}
