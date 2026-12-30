# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo.tools import split_every

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Split the packagings of the existing products into shared and extra ones.

    product_packaging stores, as the packagings of a product, those of all its
    active variants, and they usually all have the same. An archived variant
    may not, and Odoo does not recompute the stored packagings of the products
    by itself.
    """
    split_packagings(env)


def split_packagings(env):
    """Recompute the shared packagings of the products, then the extra ones.

    The product gets the packagings all its variants have, archived ones
    included, and each variant the others as extra packagings. The packagings
    themselves stay as they are.
    """
    env = env(context=dict(env.context, active_test=False))
    Template = env["product.template"]
    # The products with packagings, on any variant, or with stored ones
    groups = env["product.packaging"]._read_group([], ["product_tmpl_id"])
    templates = Template.search([("uom_ids", "!=", False)]).union(
        *(template for (template,) in groups)
    )
    done = changed = 0
    for batch_ids in split_every(1000, templates.ids):
        batch = Template.browse(batch_ids)
        old_uoms = {template: template.uom_ids for template in batch}
        variants = batch.product_variant_ids
        env.add_to_compute(Template._fields["uom_ids"], batch)
        env.add_to_compute(variants._fields["extra_uom_ids"], variants)
        changed += sum(template.uom_ids != old_uoms[template] for template in batch)
        env.invalidate_all()
        done += len(batch_ids)
        _logger.info("Checked the packagings of %s/%s products", done, len(templates))
    _logger.info("Split the packagings of %s products", changed)
