# Copyright 2017 Carlos Dauden <carlos.dauden@tecnativa.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import Command

from odoo.addons.base.tests.common import BaseCommon


class TestProductPricelistDirectPrintXLSX(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pricelist = cls.env["product.pricelist"].create(
            {
                "name": "Pricelist for test",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "3_global",
                            "price_discount": 5.00,
                            "compute_price": "discount",
                        },
                    )
                ],
            }
        )
        cls.wiz_obj = cls.env["product.pricelist.print"]

    def test_report(self):
        wiz = self.wiz_obj.with_context(
            active_model="product.pricelist",
            active_id=self.pricelist.id,
        ).create({})
        report_xlsx = self.env["ir.actions.report"]._render(
            "product_pricelist_direct_print_xlsx.report", wiz.ids
        )
        self.assertGreaterEqual(len(report_xlsx[0]), 1)
        self.assertEqual(report_xlsx[1], "xlsx")
