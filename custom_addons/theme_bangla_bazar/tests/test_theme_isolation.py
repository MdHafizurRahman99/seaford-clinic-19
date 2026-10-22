from odoo.tests import TransactionCase, tagged

from .common import THEME_MENUS, THEME_URLS, BanglaBazarWebsiteMixin, website_snapshot


@tagged('post_install', '-at_install')
class TestBanglaBazarThemeIsolation(BanglaBazarWebsiteMixin, TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        websites = cls.env['website'].search([])
        cls.snapshots_before = {website.id: website_snapshot(website) for website in websites}
        cls._setup_bangla_bazar_website()

    def _theme_menus(self):
        return self.env['website.menu'].search([
            ('website_id', '=', self.website.id),
            ('parent_id', '=', self.website.menu_id.id),
        ], order='sequence, id')

    def test_pages_exist_only_on_bangla_website(self):
        Page = self.env['website.page'].with_context(active_test=False)
        for url in THEME_URLS:
            pages = Page.search([('website_id', '=', self.website.id), ('url', '=', url)])
            self.assertEqual(len(pages), 1, f"{url} must exist exactly once on the Bangla Bazar website")
            self.assertTrue(pages.is_published, f"{url} must be published")
            self.assertTrue(pages.key.startswith('theme_bangla_bazar.'), f"{url} must be the theme page")

        leaked = self.env['ir.ui.view'].with_context(active_test=False).search([
            ('key', '=like', 'theme_bangla_bazar.%'),
            ('website_id', '!=', self.website.id),
        ])
        self.assertFalse(leaked, "Bangla Bazar views must not exist generically or on other websites")

    def test_single_homepage(self):
        homepages = self.env['website.page'].with_context(active_test=False).search([
            ('website_id', '=', self.website.id), ('url', '=', '/'),
        ])
        self.assertEqual(homepages.mapped('key'), ['theme_bangla_bazar.page_home'])

    def test_main_menu(self):
        menus = self._theme_menus()
        self.assertEqual(menus.mapped('name'), THEME_MENUS)
        self.assertEqual(menus.mapped('url'), ['#', '/shop', '/about-us', '/contactus'])
        self.assertEqual(
            menus.filtered('page_id').mapped('page_id.website_id'), self.website,
            "Menu pages must point to this website's copies")
        category_menu = menus[0]
        self.assertTrue(category_menu.is_mega_menu, "Category must be a mega menu")
        self.assertIn('fetchEcomCategories', category_menu.mega_menu_classes)

    def test_category_mega_menu_lists_shop_categories(self):
        category = self.env['product.public.category'].create({'name': 'BB Test Spices'})
        self.env['product.template'].create({
            'name': 'BB Test Turmeric', 'list_price': 40, 'company_id': self.company.id,
            'is_published': True, 'public_categ_ids': [(4, category.id)],
        })
        self.env['theme.utils'].with_context(website_id=self.website.id)._theme_bangla_bazar_create_category_menu(self.website)
        menu = self.env['website.menu'].search([('website_id', '=', self.website.id), ('name', '=', 'Category')], order='id desc', limit=1)
        self.assertIn('BB Test Spices', menu.mega_menu_content)
        self.assertIn(f'/shop/category/{category.id}', menu.mega_menu_content)

    def test_header_and_footer_layout_only_here(self):
        View = self.env['ir.ui.view'].with_context(active_test=False)
        for key in ('theme_bangla_bazar.header_call_for_order', 'theme_bangla_bazar.header_no_call_to_action',
                    'theme_bangla_bazar.footer_descriptive_content', 'theme_bangla_bazar.footer_copyright'):
            views = View.search([('key', '=', key)])
            self.assertEqual(views.website_id, self.website, f"{key} must only exist on the Bangla Bazar website")
            self.assertTrue(all(views.mapped('active')), f"{key} must be active")
        expected = {
            'website.template_header_boxed': True,
            'website.template_header_default': False,
            'website.header_navbar_pills_style': True,
            'website.template_footer_descriptive': True,
            'portal.user_sign_in': False,
        }
        for key, active in expected.items():
            view = View.search([('key', '=', key), ('website_id', '=', self.website.id)])
            self.assertEqual(view.active, active, f"{key} on the Bangla Bazar website")

    def test_placeholder_logo_replaced(self):
        self.assertTrue(self.website.logo)
        self.assertNotEqual(self.website.logo, self.website._default_logo(), "The website still shows 'Your Logo'")
        self.assertNotEqual(self.website.favicon, self.website._default_favicon(), "The website still shows Odoo's favicon")

    def test_page_seo_from_previous_website(self):
        home = self.env['website.page'].search([('website_id', '=', self.website.id), ('url', '=', '/')])
        self.assertEqual(home.website_meta_title, 'Bangla Bazar – Online & Retail Grocery Store in Mirpur Dhaka')
        self.assertIn('grocery store in mirpur', home.website_meta_keywords)

    def test_default_product_promises_hidden(self):
        terms = self.env['ir.ui.view'].with_context(active_test=False).search([
            ('key', '=', 'website_sale.product_terms_and_conditions'),
            ('website_id', '=', self.website.id),
        ])
        self.assertTrue(terms, "The website needs its own copy of the product terms view")
        self.assertFalse(terms.active, "Odoo's placeholder product promises must be hidden")

    def test_other_websites_unchanged(self):
        for website_id, before in self.snapshots_before.items():
            after = website_snapshot(self.env['website'].browse(website_id))
            for part in before:
                self.assertEqual(
                    before[part], after[part],
                    f"Applying the theme changed {part} of website {website_id}")

    def _bundle_urls(self, bundle, website=None):
        context = {'website_id': website.id} if website else {}
        params = self.env['ir.asset'].with_context(**context)._get_asset_params()
        files, _ = self.env['ir.qweb'].with_context(**context)._get_asset_content(bundle, params)
        return [file.get('url') or '' for file in files]

    def test_styles_only_on_bangla_website(self):
        urls = self._bundle_urls('web.assets_frontend', self.website)
        self.assertIn('/theme_bangla_bazar/static/src/scss/theme.scss', urls)
        for website in self.other_websites:
            leaked = [url for url in self._bundle_urls('web.assets_frontend', website) if '/theme_bangla_bazar/' in url]
            self.assertFalse(leaked, f"Bangla Bazar styles load on {website.name}")

    def test_styles_stay_out_of_backend_and_reports(self):
        # Backend and PDF report bundles are compiled without a website, for
        # every company: no Bangla Bazar style file may end up in them.
        for bundle in ('web.assets_backend', 'web.report_assets_common', 'web.assets_web'):
            leaked = [url for url in self._bundle_urls(bundle) if '/theme_bangla_bazar/' in url]
            self.assertFalse(leaked, f"Bangla Bazar styles leak into {bundle}")

    def test_install_hook_leaves_websites_without_theme_alone(self):
        from odoo.addons.theme_bangla_bazar import _hide_shop_on_other_websites
        Menu = self.env['website.menu']
        future_shop = self.env['website'].create({'name': 'Future shop', 'company_id': self.company.id})
        Menu.create({'name': 'Shop', 'url': '/shop', 'parent_id': future_shop.menu_id.id, 'website_id': future_shop.id})
        shop_menus = Menu.search_count([('website_id', '=', future_shop.id), ('url', '=', '/shop')])

        _hide_shop_on_other_websites(self.env)

        self.assertEqual(Menu.search_count([('website_id', '=', future_shop.id), ('url', '=', '/shop')]), shop_menus)
        self.assertFalse(self.env['ir.ui.view'].with_context(active_test=False).search([
            ('key', '=', 'website_sale.header_hide_empty_cart_link'), ('website_id', '=', future_shop.id),
        ]), "A website without a theme must keep its cart icon")

    def test_shop_configured_only_on_bangla_website(self):
        self.assertEqual((self.website.shop_ppr, self.website.shop_ppg), (4, 20))
        self.assertTrue(self.website.cookies_bar)
        self.assertTrue(self.website.prevent_zero_price_sale)
        palette = self.env['ir.attachment'].search([
            ('url', '=like', '/_custom/web.assets_frontend/website/static/src/scss/options/colors/user_color_palette.scss'),
        ])
        self.assertEqual(palette.website_id, self.website, "The brand palette must be saved for this website only")
        self.assertIn('#c49a1e', palette.raw.decode())

    def test_shop_categories_in_left_column(self):
        View = self.env['ir.ui.view'].with_context(active_test=False)
        expected = {
            'website_sale.products_categories': True,
            'website_sale.option_collapse_products_categories': True,
            'website_sale.products_categories_top': False,
            'website_sale.products_attributes_top': True,
            'website_sale.product_comment': True,
        }
        for key, active in expected.items():
            view = View.search([('key', '=', key), ('website_id', '=', self.website.id)])
            self.assertEqual(view.active, active, f"{key} on the Bangla Bazar website")

    def test_home_page_storefront_blocks(self):
        home = self.env['website.page'].search([('website_id', '=', self.website.id), ('url', '=', '/')])
        arch = home.view_id.arch_db
        for snippet in ('s_carousel', 's_dynamic_snippet_category_list', 's_dynamic_snippet_products', 's_media_list'):
            self.assertIn(snippet, arch)
        for filter_xmlid in ('website_sale.dynamic_filter_newest_products',
                             'website_sale.dynamic_filter_latest_viewed_products',
                             'website_sale.dynamic_filter_category_list'):
            self.assertTrue(self.env.ref(filter_xmlid), f"{filter_xmlid} is used by the home page")

    def test_theme_restores_cart_icon(self):
        website = self.env['website'].create({'name': 'Prepared shop', 'company_id': self.company.id})
        self.env['theme.utils'].with_context(website_id=website.id).enable_view('website_sale.header_hide_empty_cart_link')
        website.theme_id = self.theme
        self.theme.with_user(self.env.ref('base.user_admin')).with_context(apply_new_theme=True)._theme_load(website)
        hide_cart = self.env['ir.ui.view'].with_context(active_test=False).search([
            ('key', '=', 'website_sale.header_hide_empty_cart_link'), ('website_id', '=', website.id),
        ])
        self.assertFalse(hide_cart.active, "The Bangla Bazar shop must always show its cart icon")

    def test_other_websites_have_no_shop_navigation(self):
        for website in self.other_websites.filtered(lambda w: w.theme_id != self.theme):
            shop_menus = self.env['website.menu'].search([
                ('website_id', '=', website.id), ('url', '=', '/shop'),
            ])
            self.assertFalse(shop_menus, f"{website.name} must not get a Shop menu")
            hide_empty_cart = self.env['ir.ui.view'].with_context(active_test=False).search([
                ('key', '=', 'website_sale.header_hide_empty_cart_link'),
                ('website_id', '=', website.id),
            ])
            self.assertTrue(hide_empty_cart.active, f"{website.name} must hide the empty cart icon")

    def test_theme_update_keeps_website_customisations(self):
        custom_menu = self.env['website.menu'].create({
            'name': 'Eid Specials',
            'url': '/shop?search=eid',
            'parent_id': self.website.menu_id.id,
            'website_id': self.website.id,
        })
        about_view = self.env['website.page'].search([
            ('website_id', '=', self.website.id), ('url', '=', '/about-us'),
        ]).view_id
        # Saving from the website editor writes `arch`, which flags arch_updated.
        about_view.write({'arch': about_view.arch_db.replace('Welcome To', 'Welcome to our family')})
        self.assertTrue(about_view.arch_updated)

        # Module update (-u) reloads the theme without the one-time set-up.
        self.theme.with_user(self.env.ref('base.user_admin'))._theme_load(self.website)
        self.env.invalidate_all()

        self.assertTrue(custom_menu.exists(), "A theme update must not delete menus added by staff")
        self.assertEqual(self._theme_menus().mapped('name'), THEME_MENUS + ['Eid Specials'])
        self.assertIn('Welcome to our family', about_view.arch_db, "A theme update must keep page edits")
        self.test_single_homepage()
