# Copyright 2026 Coder4web
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from psycopg2 import errors as pg_errors

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase
from odoo.tools import mute_logger


class TestProductTradeIn(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ProductTemplate = cls.env["product.template"]
        cls.tradein_tmpl = ProductTemplate.create(
            {
                "name": "Test Trade-In Phone",
                "type": "consu",
                "tradein_product": True,
            }
        )
        cls.tradein_product = cls.tradein_tmpl.product_variant_id
        cls.regular_tmpl = ProductTemplate.create(
            {
                "name": "Regular Non-Trade-In Item",
                "type": "consu",
                "tradein_product": False,
            }
        )
        cls.regular_product = cls.regular_tmpl.product_variant_id
        cls.GradePrice = cls.env["product.tradein.grade.price"]

    def test_offer_price_computation(self):
        rec = self.GradePrice.create(
            {
                "product_id": self.tradein_product.id,
                "grade": "a",
                "price": 1000.0,
                "margin": 13.0,
            }
        )
        self.assertEqual(rec.offer_price, 870.0)

        rec.write({"price": 2000.0, "margin": 10.0})
        self.assertEqual(rec.offer_price, 1800.0)

    def test_margin_validation(self):
        with self.assertRaises(ValidationError):
            self.GradePrice.create(
                {
                    "product_id": self.tradein_product.id,
                    "grade": "b",
                    "price": 500.0,
                    "margin": -5.0,
                }
            )

        with self.assertRaises(ValidationError):
            self.GradePrice.create(
                {
                    "product_id": self.tradein_product.id,
                    "grade": "b",
                    "price": 500.0,
                    "margin": 100.0,
                }
            )

    def test_duplicate_product_grade_constraint(self):
        self.GradePrice.create(
            {
                "product_id": self.tradein_product.id,
                "grade": "a",
                "price": 1000.0,
                "margin": 13.0,
            }
        )
        with (
            mute_logger("odoo.sql_db"),
            self.assertRaises(pg_errors.UniqueViolation),
            self.cr.savepoint(),
        ):
            self.GradePrice.create(
                {
                    "product_id": self.tradein_product.id,
                    "grade": "a",
                    "price": 900.0,
                    "margin": 10.0,
                }
            )

    def test_generate_grades_idempotent(self):
        self.GradePrice.create(
            {
                "product_id": self.tradein_product.id,
                "grade": "a",
                "price": 1200.0,
                "margin": 13.0,
            }
        )

        self.tradein_tmpl.action_generate_tradein_grades()
        grades = self.GradePrice.search(
            [("product_id", "=", self.tradein_product.id)]
        ).mapped("grade")
        self.assertEqual(sorted(grades), ["a", "b", "c", "d"])

        # Preserves existing Grade A price
        grade_a = self.GradePrice.search(
            [
                ("product_id", "=", self.tradein_product.id),
                ("grade", "=", "a"),
            ]
        )
        self.assertEqual(grade_a.price, 1200.0)

        # Running again does not duplicate rows
        self.tradein_tmpl.action_generate_tradein_grades()
        all_rows = self.GradePrice.search(
            [("product_id", "=", self.tradein_product.id)]
        )
        self.assertEqual(len(all_rows), 4)

    def test_get_offer_price_helper(self):
        self.assertEqual(
            self.GradePrice.get_offer_price(self.tradein_product, "c"),
            0.0,
        )
        self.GradePrice.create(
            {
                "product_id": self.tradein_product.id,
                "grade": "c",
                "price": 500.0,
                "margin": 20.0,
            }
        )
        self.assertEqual(
            self.GradePrice.get_offer_price(self.tradein_product, "c"),
            400.0,
        )

    def test_get_offer_price_missing_args(self):
        self.assertEqual(self.GradePrice.get_offer_price(False, "a"), 0.0)
        self.assertEqual(
            self.GradePrice.get_offer_price(self.tradein_product, False),
            0.0,
        )

    def test_duplicate_grade_on_write(self):
        grade_a = self.GradePrice.create(
            {
                "product_id": self.tradein_product.id,
                "grade": "a",
                "price": 1000.0,
                "margin": 13.0,
            }
        )
        grade_b = self.GradePrice.create(
            {
                "product_id": self.tradein_product.id,
                "grade": "b",
                "price": 800.0,
                "margin": 13.0,
            }
        )
        with (
            mute_logger("odoo.sql_db"),
            self.assertRaises(pg_errors.UniqueViolation),
            self.cr.savepoint(),
        ):
            grade_b.write({"grade": grade_a.grade})

    def test_generate_grades_on_regular_product_idempotent(self):
        self.regular_tmpl.action_generate_tradein_grades()
        rows = self.GradePrice.search([("product_id", "=", self.regular_product.id)])
        self.assertEqual(len(rows), 4)

        self.regular_tmpl.action_generate_tradein_grades()
        rows_after = self.GradePrice.search(
            [("product_id", "=", self.regular_product.id)]
        )
        self.assertEqual(len(rows_after), 4)


    def test_inverse_tradein_grade_price_ids_sets_product(self):
        self.tradein_tmpl.write(
            {
                "tradein_grade_price_ids": [
                    (
                        0,
                        0,
                        {
                            "grade": "d",
                            "price": 300.0,
                            "margin": 10.0,
                        },
                    )
                ]
            }
        )
        line = self.tradein_tmpl.tradein_grade_price_ids.filtered(
            lambda r: r.grade == "d"
        )
        self.assertEqual(len(line), 1)
        self.assertEqual(line.product_id, self.tradein_product)

    def test_generate_grades_without_variant_raises_user_error(self):
        tmpl_no_variant = self.env["product.template"].create(
            {
                "name": "Template Without Variants",
                "type": "consu",
                "tradein_product": True,
            }
        )
        tmpl_no_variant.product_variant_ids.unlink()
        with self.assertRaises(UserError):
            tmpl_no_variant.action_generate_tradein_grades()
