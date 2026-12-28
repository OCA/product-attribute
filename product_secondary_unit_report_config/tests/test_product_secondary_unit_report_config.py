# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo_test_helper import FakeModelLoader

from odoo.fields import Command
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestProductSecondaryUnitReportConfig(TransactionCase):
    def setUp(self):
        super().setUp()
        self.loader = FakeModelLoader(self.env, self.__module__)
        self.loader.backup_registry()
        self.addCleanup(self.loader.restore_registry)
        from .models import SecondaryUnitReportFake

        self.loader.update_registry((SecondaryUnitReportFake,))
        uom_unit = self.env.ref("uom.product_uom_unit")
        template = self.env["product.template"].create(
            {
                "name": "Test Product",
                "uom_id": uom_unit.id,
                "uom_po_id": uom_unit.id,
                "secondary_uom_ids": [
                    Command.create(
                        {"code": "B5", "name": "Box 5", "uom_id": uom_unit.id}
                    )
                ],
            }
        )
        self.company = self.env["res.company"].create(
            {
                "name": "Test Company",
                "secondary_uom_price_display_sale": "secondary",
                "secondary_uom_price_display_purchase": "both",
            }
        )
        self.line_vals = {
            "product_id": template.product_variant_id.id,
            "product_uom_id": uom_unit.id,
            "company_id": self.company.id,
            "secondary_uom_id": template.secondary_uom_ids.id,
        }

    def _create_line(self, **vals):
        return self.env["secondary.unit.report.fake"].create(
            dict(self.line_vals, **vals)
        )

    def test_default_presentation(self):
        """Lines without a report type or a secondary unit ignore the settings."""
        line = self._create_line()
        self.assertEqual(line.get_secondary_uom_display_mode(), "primary")
        self.assertFalse(line.report_show_price_uom())
        line = self._create_line(report_type="sale", secondary_uom_id=False)
        self.assertEqual(line.get_secondary_uom_display_mode(), "primary")
        self.assertFalse(line.report_show_price_uom())

    def test_settings_per_report_type(self):
        """Sale and purchase lines each follow their own company settings."""
        sale_line = self._create_line(report_type="sale")
        purchase_line = self._create_line(report_type="purchase")
        self.assertEqual(sale_line.get_secondary_uom_display_mode(), "secondary")
        self.assertEqual(purchase_line.get_secondary_uom_display_mode(), "both")
        self.assertFalse(sale_line.report_show_price_uom())
        self.assertTrue(purchase_line.report_show_price_uom())

    def test_primary_options(self):
        """Default and primary print the line as primary, with no price UoM."""
        line = self._create_line(report_type="sale")
        for mode in ("default", "primary"):
            self.company.secondary_uom_price_display_sale = mode
            self.assertEqual(line.get_secondary_uom_display_mode(), "primary")
            self.assertFalse(line.report_show_price_uom())
