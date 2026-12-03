# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.fields import Domain


class ProductProduct(models.Model):
    _inherit = "product.product"

    # Shadows the template's field, so that everything reading the packagings
    # through the variant (``line.product_id.uom_ids``) gets the variant's own.
    uom_ids = fields.Many2many(
        comodel_name="uom.uom",
        string="Packagings",
        compute="_compute_uom_ids",
        inverse="_inverse_uom_ids",
        search="_search_uom_ids",
        compute_sudo=True,
        domain="[('id', '!=', uom_id)]",
        help="Additional packagings for this variant which can be used for sales",
    )

    @api.depends("packaging_ids.uom_id")
    def _compute_uom_ids(self):
        """Compute the variant's packaging units from its own packagings."""
        for product in self:
            product.uom_ids = product.packaging_ids.uom_id

    def _inverse_uom_ids(self):
        """Reconcile the variant's packagings with the units set on it.

        Removes the packagings whose unit was dropped, and creates one for each
        unit added. The packagings that are kept stay untouched, with their
        barcodes, weight and volume.
        """
        to_unlink = self.env["product.packaging"]
        to_create = []
        for product in self:
            to_unlink |= product.packaging_ids.filtered(
                lambda p, uoms=product.uom_ids: p.uom_id not in uoms
            )
            to_create += [
                {"product_id": product.id, "uom_id": uom.id}
                for uom in product.uom_ids - product.packaging_ids.uom_id
            ]
        to_unlink.unlink()
        self.env["product.packaging"].create(to_create)

    def _search_uom_ids(self, operator, value):
        """Search the variants by the units of their own packagings.

        Like the compute, it does not check the access to the packagings, so
        that portal and public users can search the variants too.
        """
        if operator == "any":
            return Domain("packaging_ids", "any!", Domain("uom_id", "any", value))
        if operator not in ("in", "not in"):
            return NotImplemented
        # Like on a stored many2many, False means no packaging at all, which
        # the path through the packagings cannot express by itself.
        domain = Domain(
            "packaging_ids",
            "any!",
            Domain("uom_id", "in", [uom for uom in value if uom]),
        )
        if False in value:
            domain |= Domain("packaging_ids", "not any!", Domain.TRUE)
        return domain if operator == "in" else ~domain

    def _has_multiple_uoms(self) -> bool:
        """Whether the variant can be sold in more than one unit.

        Variant-level counterpart of the template's method, which adds the
        combo and UoM feature checks.
        """
        return (
            self.product_tmpl_id._has_multiple_uoms()
            and len(self._get_available_uoms()) > 1
        )

    def _get_available_uoms(self):
        """Return the variant's base unit and the units of its packagings.

        Variant-level counterpart of the template's method.
        """
        self.ensure_one()
        return self.uom_id | self.uom_ids
