THEME_URLS = ['/', '/about-us', '/contactus', '/privacy', '/cookie-policy']
THEME_MENUS = ['Category', 'Shop', 'About Us', 'Contact us']
# Text that only the Bangla Bazar header and footer contain.
HEADER_MARKER = 'Call for Order'
FOOTER_MARKER = 'your trusted online grocery store'


def website_snapshot(website):
    """Everything a theme could alter on a website, in comparable form."""
    env = website.env
    menus = env['website.menu'].with_context(active_test=False).search([('website_id', '=', website.id)])
    pages = env['website.page'].with_context(active_test=False).search([('website_id', '=', website.id)])
    views = env['ir.ui.view'].with_context(active_test=False).search([('website_id', '=', website.id)])
    return {
        'menus': sorted((m.name, m.url or '', m.parent_id.name or '', m.sequence) for m in menus),
        'pages': sorted((p.url, p.key, p.is_published) for p in pages),
        'views': sorted((v.key or '', v.active, v.arch_db or '') for v in views),
    }


class BanglaBazarWebsiteMixin:

    @classmethod
    def _setup_bangla_bazar_website(cls, domain=False):
        env = cls.env
        cls.theme = env.ref('base.module_theme_bangla_bazar')
        cls.company = env['res.company'].search([('name', '=ilike', 'bangla bazar')], limit=1)
        if not cls.company:
            cls.company = env['res.company'].create({
                'name': 'Bangla Bazar',
                'currency_id': env.ref('base.BDT').id,
                'country_id': env.ref('base.bd').id,
            })
        cls.other_websites = env['website'].search([])
        cls.website = env['website'].create({
            'name': 'Bangla Bazar Test Shop',
            'company_id': cls.company.id,
            'domain': domain,
        })
        cls.website.theme_id = cls.theme
        # Same path as "Use this theme" in the website app: load the theme
        # templates on the website, then run the one-time theme set-up.
        admin = env.ref('base.user_admin')
        cls.theme.with_user(admin).with_context(apply_new_theme=True)._theme_load(cls.website)
        env.invalidate_all()
