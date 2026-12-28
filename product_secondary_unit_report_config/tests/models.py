# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import fields, models


class SecondaryUnitReportFake(models.Model):
    _name = "secondary.unit.report.fake"
    _inherit = "product.secondary.unit.mixin"
    _description = "Secondary unit report fake model for tests"
    _secondary_unit_fields = {
        "qty_field": "product_uom_qty",
        "uom_field": "product_uom_id",
    }

    product_id = fields.Many2one("product.product")
    product_uom_qty = fields.Float()
    product_uom_id = fields.Many2one("uom.uom")
    company_id = fields.Many2one("res.company")
    report_type = fields.Selection([("sale", "Sale"), ("purchase", "Purchase")])

    def _get_secondary_uom_report_type(self):
        return self.report_type
