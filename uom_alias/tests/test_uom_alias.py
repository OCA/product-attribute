# Copyright (C) 2025  Renato Lima - Akretion
# License LGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.tests.common import TransactionCase


class TestUomAlias(TransactionCase):
    def setUp(self):
        super().setUp()
        self.uom_unit = self.env.ref("uom.product_uom_unit")
        self.uom_unit.write(
            {
                "alias_ids": [
                    (0, 0, {"code": "XXX"}),
                    (0, 0, {"code": "YYY"}),
                    (0, 0, {"code": "ZZZ"}),
                ]
            }
        )

    def test_search(self):
        """Testing search method with alias"""
        # Test search with alias "XXX"
        uom = self.env["uom.uom"].search([("name", "=", "XXX")])
        self.assertEqual(uom, self.uom_unit)

        # Test search with alias "YYY"
        uom = self.env["uom.uom"].search([("name", "=", "YYY")])
        self.assertEqual(uom, self.uom_unit)

        # Test search with alias "ZZZ"
        uom = self.env["uom.uom"].search([("name", "=", "ZZZ")])
        self.assertEqual(uom, self.uom_unit)

    def test_name_search(self):
        """Testing name_search method with alias"""
        # Test name_search with alias "XXX"
        uom = self.env["uom.uom"].name_search("XXX")
        self.assertTrue(uom)

        # Test name_search with alias "YYY"
        uom = self.env["uom.uom"].name_search("YYY")
        self.assertTrue(uom)

        # Test name_search with alias "ZZZ"
        uom = self.env["uom.uom"].name_search("ZZZ")
        self.assertTrue(uom)

    def test_name_search_by_name(self):
        """name_search must still find a unit by its own name"""
        result = self.env["uom.uom"].name_search(self.uom_unit.name, limit=100)
        self.assertIn(self.uom_unit.id, [rec_id for rec_id, _name in result])

    def test_search_by_name(self):
        """search must still find a unit by its own name"""
        uom = self.env["uom.uom"].search([("name", "=", self.uom_unit.name)])
        self.assertIn(self.uom_unit, uom)

    def test_search_name_keeps_the_other_criteria(self):
        """a name criterion must not drop the other criteria of the domain"""
        uoms = self.env["uom.uom"].search(
            [
                ("name", "=", "ZZZ"),
                ("category_id", "=", self.env.ref("uom.product_uom_categ_kgm").id),
            ]
        )
        self.assertNotIn(self.uom_unit, uoms)

    def test_search_prefix_operator_keeps_the_other_criteria(self):
        """the expansion of a name criterion must keep the domain structure"""
        uoms = self.env["uom.uom"].search(
            [
                "|",
                ("name", "=", "ZZZ"),
                ("name", "=", "NOPE"),
                ("category_id", "=", self.env.ref("uom.product_uom_categ_kgm").id),
            ]
        )
        self.assertNotIn(self.uom_unit, uoms)

    def test_search_negative_operator_leaves_the_criterion_untouched(self):
        """a negative criterion is not extended with the aliases"""
        uoms = self.env["uom.uom"].search([("name", "!=", "ZZZ")])
        self.assertIn(self.uom_unit, uoms)
