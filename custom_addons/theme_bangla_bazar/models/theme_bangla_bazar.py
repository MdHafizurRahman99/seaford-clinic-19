import base64

from markupsafe import escape

from odoo import models
from odoo.fields import Domain
from odoo.tools import file_open

# Settings of the previous (Odoo 18) Bangla Bazar website.
PALETTE = {
    'o-color-1': '#c49a1e',  # gold: primary, buttons
    'o-color-2': '#155730',  # green: secondary
    'o-color-3': '#E8EEEA',  # light green: light sections
    'o-color-4': '#FFFFFF',  # white: page background
    'o-color-5': '#191304',  # dark: text, dark sections
}
SHOP_DESCRIPTION = (
    'Bangla Bazar is a trusted grocery store offering a wide range of fresh produce, '
    'halal meat, fish, rice, spices, and everyday essentials.'
)
PAGE_SEO = {
    '/': {
        'website_meta_title': 'Bangla Bazar – Online & Retail Grocery Store in Mirpur Dhaka',
        'website_meta_description': (
            'Bangla Bazar – your one-stop online and Retail grocery store for your daily essentials. '
            'Fresh, affordable, and delivered to your door.'
        ),
        'website_meta_keywords': (
            'Grocery store Mirpur,grocery store near mirpur dhaka,grocery store in mirpur,'
            'Buy groceries online Bangladesh,Fresh grocery delivery Mirpur'
        ),
    },
    '/about-us': {
        'website_meta_title': 'Bangla Bazar',
        'website_meta_description': SHOP_DESCRIPTION,
        'website_meta_keywords': 'Bangla Bazar,near me,grocery',
    },
    '/contactus': {
        'website_meta_title': 'Bangla Bazar',
        'website_meta_description': SHOP_DESCRIPTION,
    },
}


class ThemeBanglaBazar(models.AbstractModel):
    _inherit = 'theme.utils'

    def _theme_bangla_bazar_records(self, theme_model):
        data_rows = self.env['ir.model.data'].sudo().search([
            ('module', '=', 'theme_bangla_bazar'),
            ('model', '=', theme_model),
        ])
        return self.env[theme_model].sudo().browse(data_rows.mapped('res_id')).exists()

    def _theme_bangla_bazar_cleanup_website(self, website):
        """Remove the default content a new website is bootstrapped with.

        Website creation copies the generic main-menu entries (Home, Shop,
        Jobs, ...) and creates its own '/' homepage. The theme provides its
        own menu and homepage, so drop those copies on this website only.
        """
        Menu = self.env['website.menu'].sudo().with_context(active_test=False)
        theme_menus = self._theme_bangla_bazar_records('theme.website.menu')
        foreign_menus = Menu.search([
            ('website_id', '=', website.id),
            ('parent_id', '=', website.menu_id.id),
            ('theme_template_id', 'not in', theme_menus.ids),
        ])
        foreign_menus.unlink()

        Page = self.env['website.page'].sudo().with_context(active_test=False)
        theme_pages = self._theme_bangla_bazar_records('theme.website.page')
        competing_homepages = Page.search([
            ('website_id', '=', website.id),
            ('url', '=', '/'),
            ('theme_template_id', 'not in', theme_pages.ids),
        ])
        competing_homepages.unlink()

    def _theme_bangla_bazar_create_category_menu(self, website):
        """The "Category" mega menu of the previous website, listing this shop's
        categories like the editor's "eCommerce Categories" mega menu option.
        Created as a regular menu so theme updates never overwrite it; staff can
        refresh it from the website editor."""
        Category = self.env['product.public.category'].sudo().with_context(website_id=website.id)
        domain = Domain(Category._get_available_category_domain(website.id)) & Domain('parent_id', '=', False)
        categories = Category.search(domain).filtered('has_published_products')[:8]
        columns = []
        for category in categories:
            links = ''.join(
                f'<a class="nav-link px-0" href="/shop/category/{sub.id}">{escape(sub.name)}</a>'
                for sub in category.child_id.filtered('has_published_products')
            )
            columns.append(
                '<div class="col-12 col-lg-3 pt16 pb24">'
                f'<h4 class="h5 fw-bold mt-0"><a class="nav-link p-0 text-black" href="/shop/category/{category.id}">'
                f'{escape(category.name)}</a></h4>'
                '<div class="s_hr pt4 pb16"><hr class="w-100 mx-auto" '
                'style="border-top-width: 2px; border-top-color: var(--primary);"/></div>'
                f'<nav class="nav flex-column">{links}</nav></div>'
            )
        if not columns:
            columns.append('<div class="col-12 pt16 pb24"><a class="nav-link p-0 fw-bold" href="/shop">All products</a></div>')
        self.env['website.menu'].sudo().create({
            'name': 'Category',
            'url': '#',
            'website_id': website.id,
            'parent_id': website.menu_id.id,
            'sequence': 0,
            'mega_menu_classes': 'fetchEcomCategories',
            'mega_menu_content': (
                '<section class="s_mega_menu_odoo_menu pt16 o_colored_level o_cc o_cc1">'
                f'<div class="container"><div class="row">{"".join(columns)}</div></div></section>'
            ),
        })

    def _theme_bangla_bazar_set_brand_images(self, website):
        """Logo and favicon of the previous website, but never replace ones
        that were already uploaded."""
        website = website.sudo()
        if not website.logo or website.logo == website._default_logo():
            with file_open('theme_bangla_bazar/static/src/img/logo.webp', 'rb') as logo:
                website.logo = base64.b64encode(logo.read())
        if not website.favicon or website.favicon == website._default_favicon():
            with file_open('theme_bangla_bazar/static/src/img/favicon.ico', 'rb') as favicon:
                website.favicon = base64.b64encode(favicon.read())

    def _theme_bangla_bazar_configure_shop(self, website):
        website.sudo().write({
            'shop_ppr': 4,
            'shop_ppg': 20,
            'prevent_zero_price_sale': True,
            'cookies_bar': True,
        })

    def _theme_bangla_bazar_set_seo(self, website):
        pages = self.env['website.page'].sudo().search([('website_id', '=', website.id)])
        for page in pages:
            if page.url in PAGE_SEO:
                page.write(PAGE_SEO[page.url])

    def _theme_bangla_bazar_set_palette(self):
        """Colours of the previous website, as the website palette (what the
        editor's colour picker edits). Saved for the current website only."""
        self.env['website.assets'].make_scss_customization(
            '/website/static/src/scss/options/colors/user_color_palette.scss', PALETTE)

    def _theme_bangla_bazar_post_copy(self, mod):
        # Layout of the previous website: rounded box header with pill links,
        # descriptive footer, no "Sign in" link.
        self.enable_view('website.template_header_boxed')
        self.enable_view('website.header_navbar_pills_style')
        self.enable_view('website.template_footer_descriptive')
        self.disable_view('portal.user_sign_in')
        # Odoo's default product promises ("30-day money-back guarantee",
        # "Shipping: 2-3 Business Days") are not Bangla Bazar's policies.
        self.disable_view('website_sale.product_terms_and_conditions')
        # A shop always shows its cart, even if the install hook hid the
        # empty cart while this website still used another theme.
        self.disable_view('website_sale.header_hide_empty_cart_link')
        # Shop page: categories in the left column (collapsible sub-categories),
        # attribute filters above the products, product reviews.
        self.enable_view('website_sale.products_categories')
        self.enable_view('website_sale.option_collapse_products_categories')
        self.disable_view('website_sale.products_categories_top')
        self.enable_view('website_sale.products_attributes_top')
        self.enable_view('website_sale.product_comment')

        website = self.env['website'].get_current_website()
        if website:
            self._theme_bangla_bazar_cleanup_website(website)
            self._theme_bangla_bazar_create_category_menu(website)
            self._theme_bangla_bazar_set_brand_images(website)
            self._theme_bangla_bazar_configure_shop(website)
            self._theme_bangla_bazar_set_seo(website)
            self._theme_bangla_bazar_set_palette()
