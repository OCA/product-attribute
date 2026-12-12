# Copyright 2015 OdooMRP team
# Copyright 2015 AvanzOSC
# Copyright 2015 Tecnativa
# Copyright 2019 Tecnativa - Pedro M. Baeza
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models
from odoo.fields import Domain
from odoo.tools.misc import unique


class ProductTemplate(models.Model):
    _inherit = "product.template"

    customer_ids = fields.One2many(
        comodel_name="product.customerinfo",
        inverse_name="product_tmpl_id",
    )

    variant_customer_ids = fields.One2many(
        comodel_name="product.customerinfo",
        inverse_name="product_tmpl_id",
    )

    @api.depends_context(
        "display_default_code", "company_id", "partner_id", "display_customer_code"
    )
    def _compute_display_name(self):
        # OVERRIDE: use the customer product codes, unless the
        # ``display_customer_code`` context key is set to False
        def get_display_name(name, code):
            if self.env.context.get("display_default_code", True) and code:
                return f"[{code}] {name}"
            return name

        super()._compute_display_name()
        partner_id = self.env.context.get("partner_id")
        if not partner_id or not self.env.context.get("display_customer_code", True):
            return
        partner_ids = [
            partner_id,
            self.env["res.partner"].browse(partner_id).commercial_partner_id.id,
        ]
        company_id = self.env.context.get("company_id")

        # all users don't have access to seller and partner
        # check access and use superuser
        self.check_access("read")

        product_template_ids = self.sudo().ids
        supplier_info_by_template = {}
        if partner_ids:
            # prefetch the fields used by the `display_name`
            domain = Domain.AND(
                [
                    Domain("product_tmpl_id", "in", product_template_ids),
                    Domain("product_id", "=", False),
                    Domain("partner_id", "in", partner_ids),
                ]
            )
            if company_id:
                domain &= Domain("company_id", "in", [company_id, False])

            supplier_info = (
                self.env["product.customerinfo"]
                .sudo()
                .search_fetch(
                    domain,
                    ["product_tmpl_id", "company_id", "product_name", "product_code"],
                )
            )
            for r in supplier_info:
                supplier_info_by_template.setdefault(r.product_tmpl_id, []).append(r)

        for product_template in self.sudo():
            name = product_template.name
            product_supplier_info = (
                supplier_info_by_template.get(product_template) or []
            )
            if product_supplier_info:
                temp = []
                for s in product_supplier_info:
                    temp.append(
                        get_display_name(
                            s.product_name or name,
                            s.product_code or product_template.default_code,
                        )
                    )
                # => Feature drop here,
                # one record can only have one display_name now,
                # instead separate with `,`
                product_template.display_name = ", ".join(unique(temp))

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        res = super().name_search(name, domain, operator, limit)
        domain = Domain(domain or Domain.TRUE)
        res_ids_len = len(res)
        if (
            not name
            and limit
            or not self.env.context.get("partner_id")
            or res_ids_len >= limit
        ):
            return res
        limit -= res_ids_len
        customer_domain = self.env["product.customerinfo"]._get_name_search_domain(
            self.env.context.get("partner_id"), operator, name
        )
        products = self.search_fetch(
            Domain("customer_ids", "any", customer_domain) & domain,
            ["display_name"],
            limit=limit,
        )
        return res + [(product.id, product.display_name) for product in products.sudo()]
