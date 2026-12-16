# Copyright 2015 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestComputeVolumeOnProduct(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.product = cls.env["product.product"].new()
        cls.uom_m = cls.env["uom.uom"].search([("name", "=", "m")])
        # uom cm is archived by default
        cls.uom_mm = cls.env["uom.uom"].search([("name", "=", "mm")])

    def test_it_computes_volume_in_cm(self):
        self.product.product_length = 100.0
        self.product.product_height = 2000.0
        self.product.product_width = 1000.0
        self.product.dimensional_uom_id = self.uom_mm
        self.assertAlmostEqual(0.2, self.product.volume)
        self.product.volume = 1.0
        self.assertAlmostEqual(1.0, self.product.volume)

    def test_it_computes_volume_in_meters(self):
        self.product.product_length = 6.0
        self.product.product_height = 2.0
        self.product.product_width = 10.0
        self.product.dimensional_uom_id = self.uom_m
        self.assertAlmostEqual(120, self.product.volume)

    def test_it_computes_volume_in_cubic_feet(self):
        self.env["ir.config_parameter"].sudo().set_str(
            "product.volume_in_cubic_feet", "1"
        )
        self.product.product_length = 1.0
        self.product.product_height = 1.0
        self.product.product_width = 1.0
        self.product.dimensional_uom_id = self.uom_m
        uom_m3 = self.env.ref("uom.product_uom_cubic_meter")
        uom_ft3 = self.env.ref("uom.product_uom_cubic_foot")
        expected = uom_m3._compute_quantity(1.0, uom_ft3, round=False)
        self.assertAlmostEqual(expected, self.product.volume, places=2)

    def test_invalid_dimensional_uom_raises_on_product(self):
        uom_kg = self.env.ref("uom.product_uom_kgm")
        with self.assertRaises(ValidationError):
            self.env["product.product"].create(
                {
                    "name": "Invalid UoM Product",
                    "dimensional_uom_id": uom_kg.id,
                }
            )


class TestComputeVolumeOnTemplate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.template = cls.env["product.template"].new()
        cls.uom_m = cls.env["uom.uom"].search([("name", "=", "m")])
        cls.uom_mm = cls.env["uom.uom"].search([("name", "=", "mm")])

    def test_it_computes_volume_in_cm(self):
        self.template.product_length = 100.0
        self.template.product_height = 2000.0
        self.template.product_width = 1000.0
        # uom cm is archived by default
        self.template.dimensional_uom_id = self.uom_mm
        self.assertAlmostEqual(0.2, self.template.volume)
        self.template.volume = 1.0
        self.assertAlmostEqual(1.0, self.template.volume)

    def test_it_computes_volume_in_meters(self):
        self.template.product_length = 6.0
        self.template.product_height = 2.0
        self.template.product_width = 10.0
        self.template.dimensional_uom_id = self.uom_m
        self.assertAlmostEqual(120, self.template.volume)

    def test_it_computes_volume_in_cubic_feet(self):
        self.env["ir.config_parameter"].sudo().set_str(
            "product.volume_in_cubic_feet", "1"
        )
        self.template.product_length = 1.0
        self.template.product_height = 1.0
        self.template.product_width = 1.0
        self.template.dimensional_uom_id = self.uom_m
        uom_m3 = self.env.ref("uom.product_uom_cubic_meter")
        uom_ft3 = self.env.ref("uom.product_uom_cubic_foot")
        expected = uom_m3._compute_quantity(1.0, uom_ft3, round=False)
        self.assertAlmostEqual(expected, self.template.volume, places=2)

    def test_invalid_dimensional_uom_raises_on_template(self):
        uom_unit = self.env.ref("uom.product_uom_unit")
        with self.assertRaises(ValidationError):
            self.env["product.template"].create(
                {
                    "name": "Invalid UoM Template",
                    "dimensional_uom_id": uom_unit.id,
                }
            )
