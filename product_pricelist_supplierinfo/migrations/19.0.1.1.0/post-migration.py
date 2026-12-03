# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api


def migrate(cr, version):
    """Drop privilege from access group"""
    env = api.Environment(cr, api.SUPERUSER_ID, {})
    env.ref(
        "product_pricelist_supplierinfo.group_supplierinfo_pricelist_sale_margin",
    ).privilege_id = False
