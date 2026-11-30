"""Seaford East footer numbers and no patient reviews.

* Footer: Emergency shows 000 and After Hours 1800 022 222 (both showed the
  clinic number), plus an "Opening Hours: (03) 9786 0002" line above them.
  The clinic number itself stays (03) 9786 0002.
* Home page: remove the "Patient Feedback / What Our Patients Say" section.

The home page data file is ``noupdate="1"``, so the live page is not reloaded
from it. All changes are made in place, only on views that belong to the
Seaford East website, so nothing else on the page (or on Central) changes.
"""
import copy
import json

from lxml import etree

from odoo import SUPERUSER_ID, api

MODULE = 'theme_medical_clinic_east'
CLINIC_PHONE = '(03) 9786 0002'

FOOTER_REPLACEMENTS = (
    ('Emergency: <strong>(03) 9786 0002</strong>', 'Emergency: <strong>000</strong>'),
    ('After Hours: <strong>(03) 9786 0002</strong>', 'After Hours: <strong>1800 022 222</strong>'),
)

REVIEWS_XPATH = "//section[.//h2[contains(normalize-space(.), 'What Our Patients Say')]]"


def _remove_reviews(arch):
    root = etree.fromstring(arch)
    sections = root.xpath(REVIEWS_XPATH)
    if not sections:
        return None
    for section in sections:
        # remove() also drops the section's trailing whitespace.
        section.getparent().remove(section)
    return etree.tostring(root, encoding='unicode')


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


def _rewrite_views(cr, website_ids, key, transform):
    """Apply ``transform`` to every language of the matching views' arch."""
    cr.execute(
        "SELECT id, arch_db FROM ir_ui_view WHERE website_id IN %s AND key = %s",
        [website_ids, key],
    )
    for view_id, arch_db in cr.fetchall():
        changed = False
        for lang, arch in (arch_db or {}).items():
            new_arch = transform(arch) if arch else None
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
    website_ids = tuple(websites.ids)
    env.flush_all()

    for old, new in FOOTER_REPLACEMENTS:
        cr.execute(
            """
            UPDATE ir_ui_view
               SET arch_db = replace(arch_db::text, %s, %s)::jsonb
             WHERE website_id IN %s
               AND key = %s
               AND arch_db::text LIKE %s
            """,
            # Plain ASCII without quotes, so its JSON text form is identical.
            [old, new, website_ids, f'{MODULE}.custom_footer', f'%{old}%'],
        )
    _rewrite_views(cr, website_ids, f'{MODULE}.custom_footer', _add_opening_hours_line)
    _rewrite_views(cr, website_ids, f'{MODULE}.page_home', _remove_reviews)

    env['ir.ui.view'].invalidate_model(['arch_db'])
    env.registry.clear_cache('templates')
