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

    def _get_secondary_uom_report_setting(self, field_prefix, default):
        self.ensure_one()
        report_type = self.secondary_uom_id and self._get_secondary_uom_report_type()
        if not report_type:
            return default
        return self.company_id[f"{field_prefix}_{report_type}"]

    def get_secondary_uom_display_mode(self):
        """Return the price display mode on reports: primary, secondary or both."""
        return self._get_secondary_uom_report_setting(
            "secondary_uom_price_display", "primary"
        )

    def report_show_price_uom(self, uom_source=None):
        """Return whether a price on reports is followed by its UoM."""
        self.ensure_one()
        if not self.secondary_uom_id:
            return False
        display_mode = self.get_secondary_uom_display_mode()
        if display_mode == "primary":
            # The Second Qty column is only shown in this mode.
            return not self._get_secondary_uom_report_setting(
                "hide_secondary_uom_column", True
            )
        # Like core, a price shows its UoM only when the line shows two UoMs.
        return display_mode == "both"
