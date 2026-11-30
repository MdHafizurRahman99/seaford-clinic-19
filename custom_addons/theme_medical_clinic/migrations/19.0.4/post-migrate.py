"""Seaford Central phone number: (03) 9786 0008 everywhere.

The theme files now use 0008. Several live views on the Central website
were edited in the website editor (footer, top bar, appointments page,
header text), so they are not reloaded from the files. Instead, swap just
the phone number text inside them, keeping every other edit.

Only views that belong to the Central website are touched. Seaford East
keeps its own number, (03) 9786 0002.
"""
from odoo import SUPERUSER_ID, api

MODULE = 'theme_medical_clinic'

REPLACEMENTS = (
    ('9786 0002', '9786 0008'),
    ('0397860002', '0397860008'),
)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    websites = env['website'].sudo().search([('theme_id.name', '=', MODULE)])
    if not websites:
        return

    env.flush_all()
    for old, new in REPLACEMENTS:
        # arch_db holds one arch per language (en_US, en_AU, ...); replace in all.
        cr.execute(
            """
            UPDATE ir_ui_view
               SET arch_db = replace(arch_db::text, %s, %s)::jsonb
             WHERE website_id IN %s
               AND arch_db::text LIKE %s
            """,
            [old, new, tuple(websites.ids), f'%{old}%'],
        )
    env['ir.ui.view'].invalidate_model(['arch_db'])
    env.registry.clear_cache('templates')
