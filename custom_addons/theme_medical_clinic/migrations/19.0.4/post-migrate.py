"""Seaford Central phone number: (03) 9786 0008 everywhere.

The theme files now use 0008. Several live views on the Central website
were edited in the website editor (footer, top bar, appointments page,
header text), so they are not reloaded from the files. Instead, swap just
the phone number text inside them, keeping every other edit.

The footer also gets an "Opening Hours: (03) 9786 0008" line above
Emergency / After Hours, copied from the live Emergency line so it keeps
that footer's styling.

Only views that belong to the Central website are touched. Seaford East
keeps its own number, (03) 9786 0002.
"""
import copy
import json

from lxml import etree

from odoo import SUPERUSER_ID, api

MODULE = 'theme_medical_clinic'
CLINIC_PHONE = '(03) 9786 0008'

REPLACEMENTS = (
    ('9786 0002', '9786 0008'),
    ('0397860002', '0397860008'),
)


def _add_opening_hours_line(arch):
    """Insert the Opening Hours phone line before the footer's Emergency line."""
    root = etree.fromstring(arch)
    if root.xpath("//p[starts-with(normalize-space(.), 'Opening Hours:')]"):
        return None
    emergency = root.xpath("//p[starts-with(normalize-space(.), 'Emergency:')]")
    if not emergency:
        return None
    emergency = emergency[0]
    line = copy.deepcopy(emergency)  # same classes/styles and trailing whitespace
    line.text = 'Opening Hours: '
    strong = line.find('strong')
    if strong is None:
        return None
    strong.text = CLINIC_PHONE
    emergency.addprevious(line)
    return etree.tostring(root, encoding='unicode')


def _update_footer(cr, website_ids):
    cr.execute(
        "SELECT id, arch_db FROM ir_ui_view WHERE website_id IN %s AND key = %s",
        [website_ids, f'{MODULE}.custom_footer'],
    )
    for view_id, arch_db in cr.fetchall():
        changed = False
        for lang, arch in (arch_db or {}).items():
            new_arch = _add_opening_hours_line(arch) if arch else None
            if new_arch is not None:
                arch_db[lang] = new_arch
                changed = True
        if changed:
            cr.execute("UPDATE ir_ui_view SET arch_db = %s WHERE id = %s",
                       [json.dumps(arch_db), view_id])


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
    _update_footer(cr, tuple(websites.ids))
    env['ir.ui.view'].invalidate_model(['arch_db'])
    env.registry.clear_cache('templates')
