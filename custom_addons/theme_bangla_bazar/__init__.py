from . import models


def _hide_shop_on_other_websites(env):
    """Installing website_sale for Bangla Bazar adds a Shop menu and a cart
    icon to every existing website. Remove them from the websites that already
    use another theme, so the other company websites keep their navigation.
    Websites without a theme yet (e.g. the future Bangla Bazar website) are
    left alone.
    """
    theme = env.ref('base.module_theme_bangla_bazar')
    websites = env['website'].search([('theme_id', 'not in', [False, theme.id])])
    for website in websites:
        env['website.menu'].with_context(active_test=False).search([
            ('website_id', '=', website.id),
            ('url', '=', '/shop'),
            ('theme_template_id', '=', False),
        ]).unlink()
        env['theme.utils'].with_context(website_id=website.id).enable_view(
            'website_sale.header_hide_empty_cart_link')
