from odoo.addons.base.tests.common import BaseCommon


class TestProductCompanyDefault(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_2 = cls.env["res.company"].create({"name": "Company 2"})
        cls.env.user.company_ids += cls.company_2
        cls.set_param(True)

    @classmethod
    def set_param(cls, value):
        cls.env["ir.config_parameter"].sudo().set_bool(
            "product_company_default.default_company_enable", value
        )

    def test_default_company(self):
        for company in (self.company, self.company_2):
            with self.subTest(company=company.name):
                env = self.env["product.template"].with_company(company)
                templates = env.create([{"name": "Test 1"}, {"name": "Test 2"}])
                product = (
                    self.env["product.product"]
                    .with_company(company)
                    .create({"name": "Test Product"})
                )
                self.assertEqual(templates.company_id, company)
                self.assertEqual(product.company_id, company)
                self.assertEqual(product.product_tmpl_id.company_id, company)

    def test_explicit_company(self):
        template = self.env["product.template"].create(
            {"name": "Shared", "company_id": False}
        )
        self.assertFalse(template.company_id)
        template = self.env["product.template"].create(
            {"name": "Other", "company_id": self.company_2.id}
        )
        self.assertEqual(template.company_id, self.company_2)

    def test_default_disabled(self):
        self.set_param(False)
        template = self.env["product.template"].create({"name": "No default"})
        self.assertFalse(template.company_id)
