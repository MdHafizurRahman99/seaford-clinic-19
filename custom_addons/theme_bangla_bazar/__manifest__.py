{
    'name': 'Bangla Bazar Website Theme',
    'description': 'Warm editorial eCommerce theme for Bangla Bazar',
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
        'data/pages/delivery.xml',
        'data/pages/returns.xml',
        'data/menu.xml',
    ],
    'assets': {
        # Only website bundles: the shared variable bundles are also compiled
        # into the backend and PDF reports of every company.
        'web.assets_frontend': [
            ('before', 'website/static/src/scss/bootstrap_overridden.scss',
             'theme_bangla_bazar/static/src/scss/bootstrap_overridden.scss'),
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
