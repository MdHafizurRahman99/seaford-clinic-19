"""Take Seaford Central live and refresh the doctor listings.

The page/menu data files are ``noupdate="1"``, so a normal module upgrade
leaves existing records untouched. Apply only the needed changes:

* Home and Our Team pages: reload from their files (new doctor cards,
  placeholder testimonials and "Nurse Jane" removed)
* Contact page: reload from its file (clinic phone number instead of the
  "(03) 0000 0000" placeholder; placeholder fax removed)
* Home page moves from /homepage to /
* Coming soon page moves to /coming-soon and is unpublished
* Home menu points at the Home page

The new fixed header (views/custom_header.xml) is enabled by the theme's
post-copy hook, which runs at the end of the upgrade.
"""
from odoo import SUPERUSER_ID, api
from odoo.tools import convert_file

MODULE = 'theme_medical_clinic'


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})

    for filename in ('data/pages/home.xml', 'data/pages/team.xml', 'data/pages/contact.xml'):
        convert_file(env, MODULE, filename, {}, mode='init', noupdate=True)

    home_page = env.ref(f'{MODULE}.page_home', raise_if_not_found=False)
    coming_soon = env.ref(f'{MODULE}.page_coming_soon', raise_if_not_found=False)
    menu_home = env.ref(f'{MODULE}.menu_home', raise_if_not_found=False)

    if coming_soon:
        coming_soon.write({'is_published': False})
        # Set the URL directly: website.page.write() also rewrites the URL of
        # every menu linked to the page, including other websites' menus.
        env.flush_all()
        cr.execute("UPDATE website_page SET url = '/coming-soon' WHERE id = %s", [coming_soon.id])
        coming_soon.invalidate_recordset(['url'])
    if home_page:
        # website.page.write() would make "/" unique per website and turn it
        # into "/-1" (the archived default homepage still owns "/"). The
        # coming soon page used "/" the same way, so set it directly.
        env.flush_all()
        cr.execute("UPDATE website_page SET url = '/' WHERE id = %s", [home_page.id])
        home_page.invalidate_recordset(['url'])
    if menu_home and home_page:
        menu_home.write({'page_id': home_page.id, 'url': '/'})
