import base64

from odoo import models
from odoo.tools import file_open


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

    def _theme_bangla_bazar_set_logo(self, website):
        """Replace Odoo's "Your Logo" placeholder, but never an uploaded logo."""
        website = website.sudo()
        if website.logo and website.logo != website._default_logo():
            return
        if website.company_id.logo:
            website.logo = website.company_id.logo
        else:
            with file_open('theme_bangla_bazar/static/src/img/bangla_bazar_mark.svg', 'rb') as mark:
                website.logo = base64.b64encode(mark.read())

    def _theme_bangla_bazar_configure_shop(self, website):
        """Grocery-friendly shop grid: 4 columns, add-to-cart button on every
        card, and whole packshots (contained) instead of cropped photos."""
        website.sudo().write({
            'shop_ppr': 4,
            'shop_ppg': 24,
            'shop_opt_products_design_classes': ' '.join([
                'o_wsale_products_opt_layout_catalog',
                'o_wsale_products_opt_design_cards',
                'o_wsale_products_opt_name_color_regular',
                'o_wsale_products_opt_rounded_2',
                'o_wsale_products_opt_img_hover_zoom_out_light',
                'o_wsale_products_opt_has_cta',
                'o_wsale_products_opt_actions_inline',
                'o_wsale_products_opt_actions_theme',
                'o_wsale_products_opt_has_wishlist',
                'o_wsale_products_opt_wishlist_fixed',
                'o_wsale_products_opt_cc1',
            ]),
        })

    def _theme_bangla_bazar_set_palette(self):
        """Brand colours as the website palette (what the editor's colour
        picker edits). Saved as a customization of the current website only."""
        self.env['website.assets'].make_scss_customization(
            '/website/static/src/scss/options/colors/user_color_palette.scss', {
                'o-color-1': '#C84A2F',  # market red: primary, buttons
                'o-color-2': '#F0B33A',  # turmeric gold: accent
                'o-color-3': '#F8EEDB',  # cream: light sections
                'o-color-4': '#FFFDF8',  # paper: page background
                'o-color-5': '#173D35',  # bottle green: dark sections, text
            })

    def _theme_bangla_bazar_post_copy(self, mod):
        self.enable_view('theme_bangla_bazar.market_notice_bar')
        self.enable_view('theme_bangla_bazar.market_footer')
        self.enable_view('website.option_footer_scrolltop')
        # Odoo's default product promises ("30-day money-back guarantee",
        # "Shipping: 2-3 Business Days") are not Bangla Bazar's policies.
        self.disable_view('website_sale.product_terms_and_conditions')
        # A shop always shows its cart, even if the install hook hid the
        # empty cart while this website still used another theme.
        self.disable_view('website_sale.header_hide_empty_cart_link')

        website = self.env['website'].get_current_website()
        if website:
            self._theme_bangla_bazar_cleanup_website(website)
            self._theme_bangla_bazar_set_logo(website)
            self._theme_bangla_bazar_configure_shop(website)
            self._theme_bangla_bazar_set_palette()
