# Copyright 2021 Tecnativa - Sergio Teruel
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo_test_helper import FakeModelLoader

from odoo import Command
from odoo.tests import Form, TransactionCase


class TestProductSecondaryUnitMixin(TransactionCase, FakeModelLoader):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.loader = FakeModelLoader(cls.env, cls.__module__)
        cls.loader.backup_registry()
        cls.addClassCleanup(cls.loader.restore_registry)
        from .models import SecondaryUnitFake

        cls.loader.update_registry((SecondaryUnitFake,))
        cls.product_uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.product_uom_dozen = cls.env.ref("uom.product_uom_dozen")
        cls.product_template = cls.env["product.template"].create(
            {
                "name": "test",
                "uom_id": cls.product_uom_unit.id,
                "uom_po_id": cls.product_uom_unit.id,
                "secondary_uom_ids": [
                    (
                        0,
                        0,
                        {
                            "code": "C5",
                            "name": "box 5",
                            "uom_id": cls.product_uom_unit.id,
                            "factor": 5,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "code": "C10",
                            "name": "box 10",
                            "uom_id": cls.product_uom_unit.id,
                            "factor": 10,
                        },
                    ),
                    Command.create(
                        {
                            "code": "C3",
                            "name": "box 3",
                            "uom_id": cls.product_uom_unit.id,
                            "factor": 3,
                        }
                    ),
                ],
            }
        )
        cls.secondary_unit_box_5 = cls.product_template.secondary_uom_ids[0]
        cls.secondary_unit_box_10 = cls.product_template.secondary_uom_ids[1]
        cls.secondary_unit_box_3 = cls.product_template.secondary_uom_ids[2]
        # Fake model which inherit from
        cls.secondary_unit_fake = cls.env["secondary.unit.fake"].create(
            {
                "name": "Secondary unit fake",
                "product_id": cls.product_template.product_variant_ids.id,
                "product_uom_id": cls.product_uom_unit.id,
            }
        )

    def test_product_secondary_unit_mixin(self):
        fake_model = self.secondary_unit_fake

        fake_model.write(
            {"secondary_uom_qty": 2, "secondary_uom_id": self.secondary_unit_box_5.id}
        )
        self.assertEqual(fake_model.product_uom_qty, 10.0)

        fake_model.write(
            {"secondary_uom_qty": 2, "secondary_uom_id": self.secondary_unit_box_10.id}
        )
        self.assertEqual(fake_model.product_uom_qty, 20.0)

        fake_model.write({"product_uom_qty": 40.0})
        self.assertEqual(fake_model.secondary_uom_qty, 4)

        # Test onchange helper method
        fake_model.write(
            {"secondary_uom_qty": 1, "secondary_uom_id": self.secondary_unit_box_10.id}
        )
        fake_model.flush()
        fake_model.product_uom_id = self.product_uom_dozen
        fake_model._onchange_helper_product_uom_for_secondary()
        self.assertEqual(fake_model.secondary_uom_qty, 12)

    def test_product_secondary_unit_mixin_no_uom(self):
        # If secondary_uom_id is not informed product_qty on target model is
        # not computed.
        fake_model = self.secondary_unit_fake
        fake_model.secondary_uom_qty = 23
        self.assertEqual(fake_model.product_uom_qty, 0)

    def test_product_secondary_unit_mixin_no_uom_onchange(self):
        # If secondary_uom_id is not informed secondary_uom_qty on source
        # model is not computed.
        fake_model = self.secondary_unit_fake
        # import pdb ; pdb.set_trace()
        fake_model._onchange_helper_product_uom_for_secondary()
        self.assertEqual(fake_model.secondary_uom_qty, 0)

    def test_chained_compute_field(self):
        """Secondary_uom_qty has not been computed when secondary_uom_id changes"""
        fake_model = self.secondary_unit_fake
        fake_model.secondary_uom_qty = 2.0
        fake_model.secondary_uom_id = self.secondary_unit_box_5
        self.assertEqual(fake_model.product_uom_qty, 10.0)
        self.assertEqual(fake_model.secondary_uom_qty, 2.0)
        fake_model.secondary_uom_id = self.secondary_unit_box_10
        self.assertEqual(fake_model.product_uom_qty, 20.0)
        self.assertEqual(fake_model.secondary_uom_qty, 2.0)

    def test_independent_type(self):
        # dependent type is already tested as dependency_type by default
        fake_model = self.secondary_unit_fake
        fake_model.secondary_uom_id = self.secondary_unit_box_5
        fake_model.secondary_uom_id.write({"dependency_type": "independent"})
        fake_model.write({"secondary_uom_qty": 2})
        self.assertEqual(fake_model.product_uom_qty, 0.0)
        self.assertEqual(fake_model.secondary_uom_qty, 2)

        fake_model.write({"product_uom_qty": 17})
        self.assertEqual(fake_model.product_uom_qty, 17)
        self.assertEqual(fake_model.secondary_uom_qty, 2)

        fake_model.write({"secondary_uom_qty": 4})
        self.assertEqual(fake_model.product_uom_qty, 17)
        self.assertEqual(fake_model.secondary_uom_qty, 4)

    def test_set_secondary_uom_keeps_qty(self):
        """Setting the secondary unit after the quantity must not reset it to 0
        nor round it through a factor that does not divide it."""
        fake_models = self.secondary_unit_fake + self.secondary_unit_fake.copy()
        fake_models.secondary_uom_id = False
        fake_models[0].product_uom_qty = 10.0
        fake_models[1].product_uom_qty = 11.0
        fake_models.secondary_uom_id = self.secondary_unit_box_3
        self.assertEqual(fake_models.mapped("product_uom_qty"), [10.0, 11.0])
        self.assertEqual(fake_models.mapped("secondary_uom_qty"), [3.33, 3.67])

    def test_set_secondary_uom_keeps_qty_form(self):
        """Same in the form, with the quantity typed or already saved."""
        with Form(self.secondary_unit_fake) as form:
            form.product_uom_qty = 10.0
            form.secondary_uom_id = self.secondary_unit_box_3
            self.assertEqual(form.product_uom_qty, 10.0)
            self.assertEqual(form.secondary_uom_qty, 3.33)
            form.secondary_uom_qty = 0.0
            self.assertEqual(form.product_uom_qty, 0.0)
        self.secondary_unit_fake.write(
            {"secondary_uom_id": False, "product_uom_qty": 10.0}
        )
        with Form(self.secondary_unit_fake) as form:
            form.secondary_uom_id = self.secondary_unit_box_3
            self.assertEqual(form.product_uom_qty, 10.0)
            self.assertEqual(form.secondary_uom_qty, 3.33)
        self.assertEqual(self.secondary_unit_fake.product_uom_qty, 10.0)
        self.assertEqual(self.secondary_unit_fake.secondary_uom_qty, 3.33)

    def test_write_secondary_uom_with_secondary_qty(self):
        """Only a secondary qty matching the quantity keeps it; another one,
        or a change of product, converts."""
        fake_model = self.secondary_unit_fake
        for secondary_qty, qty in ((3.33, 10.0), (2.0, 6.0)):
            fake_model.write({"secondary_uom_id": False, "product_uom_qty": 10.0})
            fake_model.write(
                {
                    "secondary_uom_id": self.secondary_unit_box_3.id,
                    "secondary_uom_qty": secondary_qty,
                }
            )
            self.assertEqual(fake_model.product_uom_qty, qty)
            self.assertEqual(fake_model.secondary_uom_qty, secondary_qty)
        fake_model.write({"secondary_uom_id": False, "product_uom_qty": 10.0})
        fake_model.write(
            {
                "product_id": self.product_template.product_variant_ids.id,
                "secondary_uom_id": self.secondary_unit_box_5.id,
                "secondary_uom_qty": 3,
            }
        )
        self.assertEqual(fake_model.product_uom_qty, 15.0)

    def test_secondary_uom_qty_conversion_with_different_line_uom(self):
        product_uom_litre = self.env.ref("uom.product_uom_litre")
        volume_category = self.env.ref("uom.product_uom_categ_vol")
        product_uom_millilitre = self.env["uom.uom"].create(
            {
                "name": "mL",
                "category_id": volume_category.id,
                "uom_type": "smaller",
                "factor": 1000.0,
                "rounding": 0.01,
            }
        )
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "uom_id": product_uom_millilitre.id,
                "uom_po_id": product_uom_millilitre.id,
                "secondary_uom_ids": [
                    Command.create(
                        {
                            "name": "Bottle",
                            "uom_id": product_uom_millilitre.id,
                            "factor": 1200.0,
                            "dependency_type": "dependent",
                        }
                    )
                ],
            }
        )
        bottle_secondary_uom = product_template.secondary_uom_ids
        fake_model = self.env["secondary.unit.fake"].create(
            {
                "name": "Secondary unit fake (volume)",
                "product_id": product_template.product_variant_ids.id,
                "product_uom_id": product_uom_litre.id,
                "product_uom_qty": 1.2,
                "secondary_uom_id": bottle_secondary_uom.id,
            }
        )
        self.assertEqual(fake_model.secondary_uom_qty, 1.0)

    def test_secondary_uom_qty_conversion_rounding(self):
        """Conversions round half-up, not up as _compute_quantity does by default."""
        self.secondary_unit_box_5.factor = 1.4325
        fake_model = self.secondary_unit_fake
        fake_model.write(
            {"secondary_uom_id": self.secondary_unit_box_5.id, "secondary_uom_qty": 1}
        )
        self.assertEqual(fake_model.product_uom_qty, 1.43)
        product_uom_kg = self.env.ref("uom.product_uom_kgm")
        product_uom_gram = self.env.ref("uom.product_uom_gram")
        product_template = self.env["product.template"].create(
            {
                "name": "Test kg",
                "uom_id": product_uom_kg.id,
                "uom_po_id": product_uom_kg.id,
                "secondary_uom_ids": [
                    Command.create(
                        {"name": "Bag", "uom_id": product_uom_kg.id, "factor": 1.0}
                    )
                ],
            }
        )
        fake_model = self.env["secondary.unit.fake"].create(
            {
                "name": "Secondary unit fake (weight)",
                "product_id": product_template.product_variant_ids.id,
                "product_uom_id": product_uom_gram.id,
                "product_uom_qty": 1234.1,
                "secondary_uom_id": product_template.secondary_uom_ids.id,
            }
        )
        self.assertEqual(fake_model.secondary_uom_qty, 1.23)
        fake_model.secondary_uom_qty = 2.5
        self.assertEqual(fake_model.product_uom_qty, 2500.0)
        # No intermediate rounding to the product UoM (1234.5 g is not 1.23 kg).
        sachet = self.env["product.secondary.unit"].create(
            {
                "name": "Sachet",
                "product_tmpl_id": product_template.id,
                "uom_id": product_uom_kg.id,
                "factor": 0.01,
            }
        )
        fake_model.write({"secondary_uom_id": sachet.id, "product_uom_qty": 1234.5})
        self.assertEqual(fake_model.secondary_uom_qty, 123.45)
        self.assertEqual(fake_model.product_uom_qty, 1234.5)
