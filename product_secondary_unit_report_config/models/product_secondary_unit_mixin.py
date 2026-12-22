# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import models


class ProductSecondaryUnitMixin(models.AbstractModel):
    _inherit = "product.secondary.unit.mixin"

    def _get_secondary_uom_report_type(self):
        """Return 'sale' or 'purchase' to apply the company's report settings.

        Override in the modules that own the document models. Lines with no report
        type keep the default presentation.
        """
        return None

    def get_secondary_uom_display_mode(self):
        """Return how the line is printed: primary, secondary or both.

        Whether the Second Qty column is shown is a document-level setting, so
        'default' returns 'primary' here.
        """
        self.ensure_one()
        report_type = self.secondary_uom_id and self._get_secondary_uom_report_type()
        if not report_type:
            return "primary"
        mode = self.company_id[f"secondary_uom_price_display_{report_type}"]
        return "primary" if mode == "default" else mode

    def report_show_price_uom(self):
        """Return whether a price on reports is followed by its UoM."""
        self.ensure_one()
        return (
            bool(self.secondary_uom_id)
            and self.get_secondary_uom_display_mode() == "both"
        )
