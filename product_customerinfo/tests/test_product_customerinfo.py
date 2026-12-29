# Copyright 2015 OdooMRP team
# Copyright 2015 AvanzOSC
# Copyright 2015 Tecnativa
# Copyright 2018 ForgeFlow
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.fields import Datetime, Domain

from odoo.addons.base.tests.common import BaseCommon


class TestProductSupplierinfoForCustomer(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.supplierinfo_model = cls.env["product.supplierinfo"]
        cls.customerinfo_model = cls.env["product.customerinfo"]
        cls.pricelist_item_model = cls.env["product.pricelist.item"]
        cls.pricelist_model = cls.env["product.pricelist"]
        cls.customer = cls._create_customer("customer1")
        cls.unknown = cls._create_customer("customer2")
        cls.product = cls.env["product.product"].create({"name": "Test product"})
        cls.customerinfo = cls._create_partnerinfo(
            "customer", cls.customer, cls.product
        )
        cls.pricelist = cls.env["product.pricelist"].create(
            {"name": "Test Pricelist", "currency_id": cls.env.ref("base.USD").id}
        )
        cls.company = cls.env.ref("base.main_company")
        cls.pricelist_item = cls.env["product.pricelist.item"].create(
            {
                "applied_on": "1_product",
                "base": "list_price",
                "name": "Test Pricelist Item",
                "pricelist_id": cls.pricelist.id,
                "compute_price": "fixed",
                "fixed_price": 100.0,
                "product_tmpl_id": cls.product.product_tmpl_id.id,
            }
        )

    @classmethod
    def _create_customer(cls, name):
        """Create a Partner."""
        return cls.env["res.partner"].create(
            {"name": name, "email": "example@yourcompany.com", "phone": 123456}
        )

    @classmethod
    def _create_partnerinfo(cls, supplierinfo_type, partner, product):
        return cls.env["product." + supplierinfo_type + "info"].create(
            {
                "partner_id": partner.id,
                "product_id": product.id,
                "product_code": "00001",
                "price": 100.0,
                "sequence": 10,
            }
        )

    def test_default_get(self):
        """checking values returned by default_get()"""
        fields = ["name"]
        values = self.customer.with_context(select_type=True).default_get(fields)
        self.assertEqual(values["customer"], False, "Incorrect default")

    def test_product_customerinfo(self):
        cond = Domain("partner_id", "=", self.customer.id)
        supplierinfos = self.supplierinfo_model.search(cond)
        self.assertEqual(len(supplierinfos), 0, "Error: Supplier found in Supplierinfo")
        cond = Domain("partner_id", "=", self.customer.id)
        customerinfos = self.customerinfo_model.search(cond)
        self.assertNotEqual(
            len(customerinfos), 0, "Error: Customer not found in Supplierinfo"
        )
        price, rule_id = self.pricelist._get_product_price_rule(
            self.product, 1, partner=self.customer
        )
        self.assertEqual(
            rule_id, self.pricelist_item.id, "Error: Price unit not found for customer"
        )
        self.assertEqual(
            price, 100.0, "Error: Price not found for product and customer"
        )

    def test_product_supplierinfo_price(self):
        price = self.product._get_price_from_customerinfo(partner_id=self.customer.id)
        self.assertEqual(
            price, 100.0, "Error: Price not found for product and customer"
        )
        self.product.company_id = self.company
        res = self.product.with_context(partner_id=self.customer.id)._price_compute(
            "partner", self.product.uom_id, self.company.currency_id, self.company
        )
        self.assertEqual(
            res[self.product.id], 100.0, "Error: Wrong price for product and customer"
        )
        res = self.product.with_context(partner_id=self.unknown.id)._price_compute(
            "partner", self.product.uom_id, self.company.currency_id, self.company
        )
        self.assertEqual(
            res[self.product.id], 1.0, "Error: price does not match list price"
        )

    def test_product_supplierinfo_discount(self):
        self.customerinfo.write({"discount": 10.0})
        self.pricelist_item.write({"base": "partner", "compute_price": "formula"})
        price = self.pricelist_item._compute_price(
            self.product.with_context(partner_id=self.customer.id),
            1,
            self.product.uom_id,
            Datetime.now(),
            self.company.currency_id,
        )
        base_price = self.pricelist_item._compute_base_price(
            self.product.with_context(partner_id=self.customer.id),
            1,
            self.product.uom_id,
            Datetime.now(),
            self.company.currency_id,
        )
        self.assertEqual(
            base_price, 100.0, "Error: Wrong base price for product and customer"
        )
        self.assertEqual(
            price, 90.0, "Error: Discount not applied for product and customer"
        )

    def test_variant_supplierinfo_price(self):
        """
        This test check the price for a customer with a product with variants.
        Create a pricelist based on partner price.
        Assign specific price for a variant (100.0) and for template (all
        other variants --> 30.0).
        """
        self.piece_template = self.env["product.template"].create(
            {
                "name": "Piece for test",
                "list_price": 10.0,
                "company_id": self.company.id,
            }
        )
        self.large_attribute = self.env["product.attribute"].create(
            {"name": "Large test", "sequence": 1}
        )
        self.large_125 = self.env["product.attribute.value"].create(
            {
                "name": "Large 125",
                "attribute_id": self.large_attribute.id,
                "sequence": 1,
            }
        )
        self.large_250 = self.env["product.attribute.value"].create(
            {
                "name": "Large 250",
                "attribute_id": self.large_attribute.id,
                "sequence": 2,
            }
        )
        self.piece_large_attribute_lines = self.env[
            "product.template.attribute.line"
        ].create(
            {
                "product_tmpl_id": self.piece_template.id,
                "attribute_id": self.large_attribute.id,
                "value_ids": [(6, 0, [self.large_125.id, self.large_250.id])],
            }
        )
        template = self.piece_template
        product = template.product_variant_ids[0]
        product_1 = template.product_variant_ids[1]

        pricelist = self.env["product.pricelist"].create(
            {
                "name": "Test Pricelist Customer",
                "currency_id": self.env.ref("base.USD").id,
            }
        )
        self.env["product.pricelist.item"].create(
            {
                "applied_on": "3_global",
                "base": "partner",
                "name": "Test Pricelist Item",
                "pricelist_id": pricelist.id,
                "compute_price": "formula",
            }
        )
        self._create_partnerinfo("customer", self.customer, product)
        price_by_template = self.customerinfo_model.create(
            {
                "partner_id": self.customer.id,
                "product_tmpl_id": template.id,
                "price": 30.0,
                "sequence": 20,
            }
        )
        res = product.with_context(partner_id=self.customer.id)._price_compute(
            "partner", product.uom_id, self.company.currency_id, self.company
        )
        self.assertEqual(res[product.id], 100.0)
        res = product_1.with_context(partner_id=self.customer.id)._price_compute(
            "partner", product_1.uom_id, self.company.currency_id, self.company
        )
        self.assertEqual(res[product_1.id], 30.0)
        # Remove template specific price, the price must be the template
        # list_price
        price_by_template.unlink()
        res = product_1.with_context(partner_id=self.customer.id)._price_compute(
            "partner", product_1.uom_id, self.company.currency_id, self.company
        )
        self.assertEqual(res[product_1.id], 10.0)

    def test_child_customer_pricing(self):
        """Test pricing for child contact of a parent customer"""
        # Create child contact
        child_customer = self._create_customer("child_customer")
        child_customer.parent_id = self.customer.id
        child_customer.is_company = False

        # Create customerinfo for parent
        self._create_partnerinfo("customer", self.customer, self.product)

        # Test that child inherits pricing from parent
        price = self.product._get_price_from_customerinfo(partner_id=child_customer.id)
        self.assertEqual(
            price, 100.0, "Error: Child customer should inherit price from parent"
        )

        # Test price computation with child customer context
        res = self.product.with_context(partner_id=child_customer.id)._price_compute(
            "partner", self.product.uom_id, self.company.currency_id, self.company
        )
        self.assertEqual(
            res[self.product.id], 100.0, "Error: Wrong price for child customer"
        )

        # Test pricelist with child customer
        price, rule_id = self.pricelist._get_product_price_rule(
            self.product, 1, partner=child_customer
        )
        self.assertEqual(price, 100.0, "Error: Price not found for child customer")

    def test_customerinfo_price_in_pricelist_currency(self):
        eur = self.env.ref("base.EUR")
        eur.active = True
        self.env["res.currency.rate"].create(
            {"currency_id": eur.id, "rate": 2.0, "company_id": self.company.id}
        )
        self.customerinfo.write({"price": 5.0, "currency_id": eur.id})
        pricelist = self.pricelist_model.create(
            {
                "name": "EUR Pricelist",
                "currency_id": eur.id,
                "item_ids": [
                    (
                        0,
                        0,
                        {
                            "applied_on": "0_product_variant",
                            "product_id": self.product.id,
                            "base": "partner",
                            "compute_price": "formula",
                        },
                    )
                ],
            }
        )
        # sale passes the customer in the context (product_customerinfo_sale)
        product = self.product.with_context(partner_id=self.customer.id)
        self.assertEqual(pricelist._get_product_price(product, 1), 5.0)
