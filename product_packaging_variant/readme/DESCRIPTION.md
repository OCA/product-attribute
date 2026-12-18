This module makes product packagings variant-specific.

Without it, a packaging added to, changed on or removed from one variant is
applied to all the other variants of the product. With it, each variant keeps
its own list of packagings, so that a variant can only be sold, bought or moved
in the packagings that really exist for it.

Every document that offers the packagings of a product variant (sale, purchase
and invoice lines, stock moves, scraps, replenishment, manufacturing orders...)
then only proposes the packagings of that variant.

The packagings are kept as in Odoo 19.3 and later: the product holds the
packagings shared by all its variants, and each variant its extra packagings.
