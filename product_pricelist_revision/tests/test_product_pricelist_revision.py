# Copyright 2019 Tecnativa - Ernesto Tejeda
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from datetime import timedelta

from odoo import Command, fields

from odoo.addons.base.tests.common import BaseCommon


class TestProductPricelistRevision(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pricelist = cls.env["product.pricelist"].create(
            {"name": "Pricelist", "item_ids": [Command.clear()]}
        )
        cls.product_category = cls.env["product.category"].create(
            {"name": "Revision Category"}
        )
        cls.product_template = cls.env["product.template"].create(
            {"name": "Revision Template", "categ_id": cls.product_category.id}
        )
        cls.product_product = cls.env["product.product"].create(
            {"name": "Revision Variant", "categ_id": cls.product_category.id}
        )
        item_model = cls.env["product.pricelist.item"]
        cls.item_global = item_model.create(
            {
                "pricelist_id": cls.pricelist.id,
                "compute_price": "discount",
                "price_discount": 15,
            }
        )
        cls.item_category = item_model.create(
            {
                "pricelist_id": cls.pricelist.id,
                "categ_id": cls.product_category.id,
                "compute_price": "discount",
                "price_discount": 10,
            }
        )
        cls.item_template = item_model.create(
            {
                "pricelist_id": cls.pricelist.id,
                "product_tmpl_id": cls.product_template.id,
                "compute_price": "fixed",
                "fixed_price": 40,
            }
        )
        cls.item_product = item_model.create(
            {
                "pricelist_id": cls.pricelist.id,
                "product_id": cls.product_product.id,
                "compute_price": "fixed",
                "fixed_price": 100,
            }
        )

    def test_search_name(self):
        item_model = self.env["product.pricelist.item"]
        for term, expected in (
            ("revision category", self.item_category),
            ("revision template", self.item_template),
            ("revision variant", self.item_product),
        ):
            with self.subTest(term=term):
                self.assertEqual(
                    item_model.search([("display_name", "ilike", term)]), expected
                )
        self.assertFalse(item_model.search([("display_name", "ilike", "zzz")]))

    def test_wizard_duplicate_fixed_items(self):
        """Duplicating several items keeps the history and computes variation."""
        items = self.item_template | self.item_product
        date_start = fields.Datetime.now() + timedelta(days=1)
        wizard = (
            self.env["product.pricelist.item.duplicate.wizard"]
            .with_context(active_ids=items.ids)
            .create({"date_start": date_start, "variation_percent": 50})
        )
        action = wizard.action_apply()
        new_items = self.env["product.pricelist.item"].search(action["domain"])
        self.assertEqual(len(new_items), 2)
        for old_item, price in ((self.item_template, 60), (self.item_product, 150)):
            new_item = new_items.filtered(lambda i, o=old_item: i.previous_item_id == o)
            with self.subTest(item=old_item.name):
                self.assertEqual(new_item.fixed_price, price)
                self.assertEqual(new_item.previous_price, old_item.fixed_price)
                self.assertAlmostEqual(new_item.variation_percent, 50)
                self.assertEqual(new_item.date_start, date_start)
                self.assertEqual(new_item.pricelist_id, self.pricelist)
                self.assertEqual(old_item.date_end, date_start - timedelta(seconds=1))

    def test_variation_percent_without_previous_price(self):
        self.assertEqual(self.item_product.variation_percent, 0)
        self.item_product.previous_item_id = self.item_template
        self.assertAlmostEqual(self.item_product.variation_percent, 150)
        self.item_template.fixed_price = 0
        self.assertEqual(self.item_product.variation_percent, 0)
