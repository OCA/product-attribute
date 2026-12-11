# Copyright 2017 Tecnativa - Sergio Teruel
# Copyright 2022 Tecnativa - Ernesto Tejeda
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from datetime import date

from odoo import Command
from odoo.tests import Form

from odoo.addons.base.tests.common import BaseCommon


class TestProductPricelistSimulation(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.template_1 = cls.env["product.template"].create(
            {"name": "Template 1", "list_price": 100.00}
        )
        attr = cls.env["product.attribute"].create({"name": "Attr"})
        attr_value_1 = cls.env["product.attribute.value"].create(
            {"name": "Value 1", "attribute_id": attr.id},
        )
        attr_value_2 = cls.env["product.attribute.value"].create(
            {"name": "Value 2", "attribute_id": attr.id},
        )
        cls.template_2 = cls.env["product.template"].create(
            {
                "name": "Template 2",
                "list_price": 1000.00,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": attr.id,
                            "value_ids": [
                                Command.set([attr_value_1.id, attr_value_2.id])
                            ],
                        }
                    )
                ],
            }
        )
        # uncheck 'show_in_simulation' in existing pricelist (just in case)
        cls.env["product.pricelist"].search([]).show_in_simulation = False
        cls.pricelist_1 = cls.env["product.pricelist"].create(
            {
                "name": "Pricelist 1",
                "currency_id": cls.env.company.currency_id.id,
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "3_global",
                            "compute_price": "fixed",
                            "fixed_price": 80.00,
                        }
                    )
                ],
            }
        )
        cls.pricelist_2 = cls.env["product.pricelist"].create(
            {
                "name": "Pricelist 2",
                "currency_id": cls.env.company.currency_id.id,
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "3_global",
                            "compute_price": "discount",
                            "price_discount": 50.00,
                        }
                    )
                ],
            }
        )
        cls.pricelist_3 = cls.env["product.pricelist"].create(
            {
                "name": "Pricelist3",
                "currency_id": cls.env.company.currency_id.id,
                "show_in_simulation": False,
            }
        )

    def test_pricelist_simulation_product_template(self):
        # # Template 1
        wizard_form = Form(
            self.env["wizard.preview.pricelist"].with_context(
                active_model="product.template", active_id=self.template_1.id
            )
        )
        self.assertAlmostEqual(wizard_form.line_ids._records[0]["price"], 80.0)
        self.assertAlmostEqual(wizard_form.line_ids._records[1]["price"], 50.0)
        # # Template 2
        wizard_form = Form(
            self.env["wizard.preview.pricelist"].with_context(
                active_model="product.template",
                active_id=self.template_2.id,
            ),
        )
        prices = [r["price"] for r in wizard_form.line_ids._records]
        self.assertEqual(prices, [80.0, 500.0, 80.0, 500.0])

    def test_pricelist_simulation_product_variant(self):
        wizard_form = Form(
            self.env["wizard.preview.pricelist"].with_context(
                active_model="product.product",
                active_id=self.template_1.product_variant_ids.id,
            ),
        )
        self.assertAlmostEqual(wizard_form.line_ids._records[0]["price"], 80.0)
        self.assertAlmostEqual(wizard_form.line_ids._records[1]["price"], 50.0)

    def test_pricelist_simulation_date_and_qty(self):
        self.pricelist_1.item_ids = [
            Command.create(
                {
                    "applied_on": "3_global",
                    "compute_price": "fixed",
                    "fixed_price": 60.00,
                    "date_start": "2030-01-01",
                    "date_end": "2030-12-31",
                    "min_quantity": 5,
                }
            )
        ]
        wizard_form = Form(
            self.env["wizard.preview.pricelist"].with_context(
                active_model="product.template", active_id=self.template_1.id
            )
        )
        for price_date, qty, expected in [
            (date(2029, 6, 1), 10, 80.0),
            (date(2030, 6, 1), 1, 80.0),
            (date(2030, 6, 1), 10, 60.0),
        ]:
            with self.subTest(price_date=price_date, qty=qty):
                wizard_form.price_date = price_date
                wizard_form.product_qty = qty
                prices = [r["price"] for r in wizard_form.line_ids._records]
                self.assertAlmostEqual(prices[0], expected)

    def test_pricelist_simulation_internal_user(self):
        user = self.env["res.users"].create(
            {
                "name": "Internal user",
                "login": "pricelist_simulation_user",
                "group_ids": [Command.set([self.env.ref("base.group_user").id])],
            }
        )
        wizard_form = Form(
            self.env["wizard.preview.pricelist"]
            .with_user(user)
            .with_context(active_model="product.template", active_id=self.template_1.id)
        )
        self.assertEqual(len(wizard_form.line_ids._records), 2)

    def test_pricelist_simulation_multi_record(self):
        wizards = self.env["wizard.preview.pricelist"].create(
            [
                {"template_id": self.template_1.id},
                {"template_id": self.template_2.id},
            ]
        )
        self.assertEqual(wizards.mapped("variant_count"), [1, 2])
        self.assertEqual([len(w.line_ids) for w in wizards], [2, 4])
