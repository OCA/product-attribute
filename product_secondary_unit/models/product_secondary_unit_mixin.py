# Copyright 2021 Tecnativa - Sergio Teruel
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, fields, models
from odoo.tools.float_utils import float_compare, float_round


class ProductSecondaryUnitMixin(models.AbstractModel):
    """
    Mixin model that allows to compute a field from a secondary unit helper
    An example is to extend any model in which you want to compute quantities
    based on secondary units. You must add a dictionary `_secondary_unit_fields`
    as class variable with the following content:
    _secondary_unit_fields = {
        "qty_field": "product_uom_qty",
        "uom_field": "product_uom"
    }

    To compute ``qty_field`` on target model, you must convert the field to computed
    writable (computed, stored and readonly=False), and you have to define the
    compute method adding ``secondary_uom_id`` and ``secondary_uom_qty`` fields
    as dependencies and calling inside to ``self._compute_helper_target_field_qty()``.

    To compute secondary units when user changes the uom field on target model,
    you must add an onchange method on uom field and call to
    ``self._onchange_helper_product_uom_for_secondary()``

    You can see an example in ``purchase_order_secondary_unit`` on purchase-workflow
    repository.
    """

    _name = "product.secondary.unit.mixin"
    _description = "Product Secondary Unit Mixin"
    _secondary_unit_fields = {}
    _product_uom_field = "uom_id"

    @api.model
    def _get_default_secondary_uom(self):
        return self.env["product.template"]._get_default_secondary_uom()

    secondary_uom_qty = fields.Float(
        string="Secondary Qty",
        digits="Product Unit of Measure",
        store=True,
        readonly=False,
        compute="_compute_secondary_uom_qty",
        precompute=True,
    )
    secondary_uom_id = fields.Many2one(
        comodel_name="product.secondary.unit",
        string="Second unit",
        ondelete="restrict",
        default=_get_default_secondary_uom,
    )

    def _get_uom_line(self):
        return self[self._secondary_unit_fields["uom_field"]]

    # TODO: This method is now not used in this module. Deprecate it in future.
    def _get_factor_line(self):
        uom_line = self._get_uom_line()
        return self.secondary_uom_id.factor * (
            uom_line.factor
            if self.product_id[self._product_uom_field] != uom_line
            else 1.0
        )

    def _get_quantity_from_line(self):
        return self[self._secondary_unit_fields["qty_field"]]

    def _get_secondary_qty_from_line(self):
        return self._convert_qty_to_secondary_uom(self._get_quantity_from_line())

    @api.model
    def _get_secondary_uom_qty_depends(self):
        if not self._secondary_unit_fields:
            return []
        return [self._secondary_unit_fields["qty_field"]]

    def _convert_qty_to_secondary_uom(self, qty):
        # Intended to be called from other operations if needed.
        self.ensure_one()
        uom_line = self._get_uom_line()
        uom_product = self.product_id[self._product_uom_field]
        if uom_line != uom_product:
            qty = uom_line._compute_quantity(qty, uom_product, round=False)
        return float_round(
            qty / (self.secondary_uom_id.factor or 1.0),
            precision_rounding=self.secondary_uom_id.uom_id.rounding,
        )

    @api.depends(lambda x: x._get_secondary_uom_qty_depends())
    def _compute_secondary_uom_qty(self):
        for line in self:
            if not line.secondary_uom_id:
                line.secondary_uom_qty = 0.0
                continue
            elif line.secondary_uom_id.dependency_type == "independent":
                continue
            line.secondary_uom_qty = line._get_secondary_qty_from_line()

    def _get_default_value_for_qty_field(self):
        return self.default_get([self._secondary_unit_fields["qty_field"]]).get(
            self._secondary_unit_fields["qty_field"]
        )

    def _compute_helper_target_field_qty(self):
        """Set the target qty field defined in model"""
        default_qty_field_value = self._get_default_value_for_qty_field()
        for rec in self:
            if not rec.secondary_uom_id:
                rec[rec._secondary_unit_fields["qty_field"]] = (
                    rec[rec._secondary_unit_fields["qty_field"]]
                    or default_qty_field_value
                )
                continue
            if rec.secondary_uom_id.dependency_type == "independent":
                if rec[rec._secondary_unit_fields["qty_field"]] == 0.0:
                    rec[
                        rec._secondary_unit_fields["qty_field"]
                    ] = default_qty_field_value
                continue
            # To avoid recompute secondary_uom_qty field when
            # secondary_uom_id changes.
            rec.env.remove_to_compute(
                field=rec._fields["secondary_uom_qty"], records=rec
            )
            qty_base = rec.secondary_uom_qty * rec.secondary_uom_id.factor
            uom_line = rec._get_uom_line()
            uom_product = rec.product_id[rec._product_uom_field]
            qty_line = uom_product._compute_quantity(
                qty_base, uom_line, rounding_method="HALF-UP"
            )
            rec[rec._secondary_unit_fields["qty_field"]] = qty_line

    def _onchange_helper_product_uom_for_secondary(self):
        """Helper method to be called from onchange method of uom field in
        target model.
        """
        if not self.secondary_uom_id:
            self.secondary_uom_qty = 0.0
            return
        elif self.secondary_uom_id.dependency_type == "independent":
            return
        self.secondary_uom_qty = self._get_secondary_qty_from_line()

    @api.onchange("secondary_uom_id")
    def _onchange_secondary_uom_id_for_qty(self):
        # Changing the unit queues a recompute of the quantity from the secondary
        # qty, which would zero the quantity while the secondary qty is still 0.
        qty_field = self._secondary_unit_fields.get("qty_field")
        if not qty_field:
            return
        qty = self._fields[qty_field]
        for field in (qty, self._fields["secondary_uom_qty"]):
            self.env.remove_to_compute(field, self)
        if (
            self[qty_field]
            and not self.secondary_uom_qty
            and self.secondary_uom_id.dependency_type == "dependent"
        ):
            self.secondary_uom_qty = self._get_secondary_qty_from_line()
            self.env.remove_to_compute(qty, self)
        else:
            self.env.add_to_compute(qty, self)

    def write(self, vals):
        qty_field = self._secondary_unit_fields.get("qty_field")
        if not qty_field or "secondary_uom_id" not in vals or qty_field in vals:
            return super().write(vals)
        uom_field = self._secondary_unit_fields["uom_field"]
        # The quantity is still in the previous product's unit of measure.
        if "secondary_uom_qty" in vals and {"product_id", uom_field} & vals.keys():
            return super().write(vals)
        to_keep = self.filtered(lambda r: r[qty_field] and not r.secondary_uom_qty)
        with self.env.protecting([self._fields[qty_field]], to_keep):
            res = super().write(vals)
        to_keep = to_keep.filtered(
            lambda r: r.secondary_uom_id.dependency_type == "dependent"
        )
        if "secondary_uom_qty" not in vals:
            self.env.add_to_compute(self._fields["secondary_uom_qty"], to_keep)
            return res
        # The form sends the secondary qty it derived; any other value converts.
        typed = to_keep.filtered(
            lambda r: float_compare(
                r._get_secondary_qty_from_line(),
                r.secondary_uom_qty,
                precision_rounding=r.secondary_uom_id.uom_id.rounding,
            )
        )
        self.env.add_to_compute(self._fields[qty_field], typed)
        return res

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        if self.secondary_uom_id and not self.env.context.get(
            "skip_default_secondary_uom_qty", False
        ):
            defaults["secondary_uom_qty"] = 1.0
        return defaults
