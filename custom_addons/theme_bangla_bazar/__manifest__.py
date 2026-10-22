{
    'name': 'Bangla Bazar Website Theme',
    'description': 'Bangla Bazar grocery shop website, based on the previous Bangla Bazar website',
    'category': 'Theme/eCommerce',
    'sequence': 910,
    'version': '19.0.1.0.0',
    'depends': ['website_sale', 'website_sale_stock'],
    'data': [
        'data/generate_primary_template.xml',
        'views/theme_bangla_bazar_templates.xml',
        'data/pages/home.xml',
        'data/pages/about.xml',
        'data/pages/contact.xml',
        'data/pages/privacy.xml',
        'data/pages/cookie_policy.xml',
        'data/menu.xml',
    ],
    'assets': {
        # Only website bundles: the shared variable bundles are also compiled
        # into the backend and PDF reports of every company. Colours come from
        # the website palette (set when the theme is applied).
        'web.assets_frontend': [
            'theme_bangla_bazar/static/src/scss/theme.scss',
        ],
        'web.assets_tests': [
            'theme_bangla_bazar/static/tests/tours/*.js',
        ],
    },
    'configurator_snippets': {
        'homepage': [],
    },
    'post_init_hook': '_hide_shop_on_other_websites',
    'author': 'Bangla Bazar',
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
    'application': True,
}
