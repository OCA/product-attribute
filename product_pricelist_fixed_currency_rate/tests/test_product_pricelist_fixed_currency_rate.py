# Copyright 2023 ForgeFlow S.L. (https://www.forgeflow.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command

from odoo.addons.base.tests.common import BaseCommon


class TestProductPricelistFixedCurrencyRate(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.eur = cls.env.ref("base.EUR")
        cls.usd = cls.env.ref("base.USD")
        cls.gbp = cls.env.ref("base.GBP")
        (cls.usd | cls.gbp).active = True
        cls.company = cls.env["res.company"].create(
            {"name": "Test", "currency_id": cls.eur.id}
        )
        cls.env.user.company_ids |= cls.company
        cls.env = cls.env(
            context=dict(cls.env.context, allowed_company_ids=cls.company.ids)
        )
        cls.product_1, cls.product_2 = cls.env["product.product"].create(
            [
                {
                    "name": "Product 1",
                    "list_price": 150.0,
                    "company_id": cls.company.id,
                },
                {
                    "name": "Product 2",
                    "list_price": 200.0,
                    "company_id": cls.company.id,
                },
            ]
        )
        cls.env["res.currency.rate"].search(
            [("currency_id", "in", (cls.usd | cls.gbp).ids)]
        ).unlink()
        cls.env["res.currency.rate"].create(
            [
                {
                    "name": "2023-01-01",
                    "rate": rate,
                    "currency_id": currency.id,
                    "company_id": cls.company.id,
                }
                for currency, rate in ((cls.usd, 1.5), (cls.gbp, 0.8))
            ]
        )
        cls.pricelist_eur = cls._create_pricelist(
            cls.eur,
            {
                "applied_on": "0_product_variant",
                "compute_price": "fixed",
                "product_id": cls.product_1.id,
                "fixed_price": 140.0,
            },
        )
        cls.pricelist_gbp = cls._create_pricelist(
            cls.gbp, {"applied_on": "3_global", "compute_price": "discount"}
        )

    @classmethod
    def _create_pricelist(cls, currency, item_vals, base_pricelist=None, rate=0.0):
        item_vals = dict(item_vals)
        if base_pricelist:
            item_vals.update(
                {
                    "applied_on": "3_global",
                    "compute_price": "discount",
                    "base": "pricelist",
                    "base_pricelist_id": base_pricelist.id,
                    "fixed_currency_rate": rate,
                }
            )
        return cls.env["product.pricelist"].create(
            {
                "name": f"Pricelist {currency.name}",
                "currency_id": currency.id,
                "company_id": cls.company.id,
                "item_ids": [Command.create(item_vals)],
            }
        )

    def test_fixed_currency_rate_price(self):
        usd = self._create_pricelist(self.usd, {}, self.pricelist_eur)
        usd_fixed = self._create_pricelist(self.usd, {}, self.pricelist_eur, 2.0)
        usd_over_gbp = self._create_pricelist(self.usd, {}, self.pricelist_gbp)
        usd_fixed_over_gbp = self._create_pricelist(
            self.usd, {}, self.pricelist_gbp, 2.0
        )
        gbp_over_eur = self._create_pricelist(self.gbp, {}, self.pricelist_eur)
        usd_fixed_over_gbp_over_eur = self._create_pricelist(
            self.usd, {}, gbp_over_eur, 2.0
        )
        products = self.product_1 | self.product_2
        # product_1 has a rule in the EUR pricelist, product_2 uses its list price
        for pricelist, expected in (
            (usd, {self.product_1: 140 * 1.5, self.product_2: 200 * 1.5}),
            (usd_fixed, {self.product_1: 140 * 2.0, self.product_2: 200 * 2.0}),
            # the GBP pricelist converts the EUR list price with regular rates
            (
                usd_over_gbp,
                {self.product_1: 150 * 0.8 * 1.5 / 0.8, self.product_2: 200 * 1.5},
            ),
            (
                usd_fixed_over_gbp,
                {self.product_1: 150 * 0.8 * 2.0, self.product_2: 200 * 0.8 * 2.0},
            ),
            # the fixed rate only applies to the last conversion of the chain
            (
                usd_fixed_over_gbp_over_eur,
                {self.product_1: 140 * 0.8 * 2.0, self.product_2: 200 * 0.8 * 2.0},
            ),
        ):
            with self.subTest(pricelist=pricelist.name, expected=expected):
                for product, price in expected.items():
                    self.assertAlmostEqual(
                        pricelist._get_product_price(product, 1.0), price
                    )
                batch = pricelist._get_products_price(products, 1.0)
                for product, price in expected.items():
                    self.assertAlmostEqual(batch[product.id], price)
        with self.subTest("target currency other than the pricelist one"):
            self.assertAlmostEqual(
                usd_fixed._get_product_price(self.product_1, 1.0, currency=self.gbp),
                140 * 0.8,
            )

    def test_rate_fields(self):
        item = self._create_pricelist(self.usd, {}, self.pricelist_eur, 2.0).item_ids
        self.assertTrue(item.is_fixed_currency_rate_applicable)
        self.assertEqual(item.actual_currency_rate, 1.5)
        self.assertAlmostEqual(item.inverse_actual_currency_rate, 1 / 1.5)
        self.assertEqual(item.inverse_fixed_currency_rate, 0.5)
        item.inverse_fixed_currency_rate = 4.0
        self.assertEqual(item.fixed_currency_rate, 0.25)
        item.fixed_currency_rate = 0.0
        self.assertEqual(item.inverse_fixed_currency_rate, 0.0)
        self.assertFalse(item.do_inverse_currency_rate)
        self.assertEqual(item.currency_rate_tooltip, "(EUR to USD rates)")
        item.toggle_do_inverse_currency_rate()
        self.assertTrue(item.do_inverse_currency_rate)
        self.assertEqual(item.currency_rate_tooltip, "(USD to EUR rates)")
        item.pricelist_id.currency_id = self.eur
        self.assertFalse(item.is_fixed_currency_rate_applicable)
