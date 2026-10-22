import lxml.html

from odoo.tests import HOST, HttpCase, tagged
from odoo.tools import config

from .common import FOOTER_MARKER, HEADER_MARKER, THEME_URLS, BanglaBazarWebsiteMixin


@tagged('post_install', '-at_install')
class TestBanglaBazarShop(BanglaBazarWebsiteMixin, HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.port = int(config['http_port'])
        cls._setup_bangla_bazar_website(domain=f'http://{HOST}:{cls.port}')
        cls.other_company = cls.other_websites[:1].company_id

        ProductTemplate = cls.env['product.template']
        cls.rice = ProductTemplate.create({
            'name': 'BB Test Miniket Rice 5kg',
            'list_price': 950.0,
            'type': 'consu',
            'is_storable': False,
            'company_id': cls.company.id,
            'is_published': True,
        })
        cls.foreign_product = ProductTemplate.create({
            'name': 'BB Test Foreign Product',
            'list_price': 10.0,
            'type': 'consu',
            'company_id': cls.other_company.id,
            'is_published': True,
        })

    def _get(self, url, host=None, expected_status=200):
        base = f'http://{host}:{self.port}' if host else ''
        response = self.url_open(base + url, allow_redirects=False)
        self.assertEqual(response.status_code, expected_status, f"{url}: unexpected HTTP status")
        return response

    def test_public_pages_render_with_theme(self):
        for url in THEME_URLS + ['/shop', '/shop/cart', '/web/login']:
            html = self._get(url).text
            self.assertIn(HEADER_MARKER, html, f"{url} is missing the Bangla Bazar header")
            self.assertIn(FOOTER_MARKER, html, f"{url} is missing the Bangla Bazar footer")
            self.assertIn('/theme_bangla_bazar/static/src/img/paystation.png', html)
            self.assertNotIn('Seaford', html, f"{url} shows clinic content")

    def test_no_odoo_placeholder_content(self):
        placeholders = ('555-555-5556', 'yourcompany.example.com', 'money-back guarantee', 'Your Company',
                        'Designed for companies', 'My Company', 'Company name')
        for url in THEME_URLS + ['/shop', self.rice.website_url, '/shop/cart', '/contactus-thank-you']:
            html = self._get(url).text
            for placeholder in placeholders:
                self.assertNotIn(placeholder, html, f"{url} shows Odoo placeholder text {placeholder!r}")

    def test_page_titles(self):
        # Titles and descriptions of the previous Bangla Bazar website.
        expected = {
            '/': 'Bangla Bazar – Online & Retail Grocery Store in Mirpur Dhaka',
            '/about-us': 'Bangla Bazar',
            '/contactus': 'Bangla Bazar',
            '/privacy': 'Privacy Policy',
            '/cookie-policy': 'Cookie Policy',
        }
        for url, title in expected.items():
            tree = lxml.html.fromstring(self._get(url).content)
            self.assertIn(title, tree.findtext('.//title'), f"{url} has the wrong <title>")
            self.assertEqual(len(tree.xpath('//main//h1')), 1, f"{url} must have exactly one <h1>")
            if url in ('/', '/about-us', '/contactus'):
                description = tree.xpath('//meta[@name="description"]/@content')
                self.assertTrue(description and len(description[0]) > 50, f"{url} needs a meta description")

    def test_contact_details_visible_to_public(self):
        html = self._get('/contactus').text
        if self.company.email:
            self.assertIn(self.company.email, html)
        if self.company.street:
            self.assertIn(self.company.street, html)

    def test_contact_form_sends_message_to_company(self):
        if not self.company.email:
            self.company.email = 'hello@banglabazarbd.shop'
        # The first tour compiles the website's test bundle, which is slow on dev machines.
        self.start_tour('/contactus', 'bangla_bazar_contact_form', timeout=300)
        mail = self.env['mail.mail'].search([('reply_to', 'ilike', 'karim.contact@example.com')])
        self.assertEqual(len(mail), 1, "The contact form must create exactly one email")
        self.assertEqual(mail.email_to, self.company.email)
        self.assertIn('Delivery time to Mirpur', mail.subject)
        self.assertIn('Rahman Traders', mail.body_html)

    def test_unknown_page_is_themed_404(self):
        html = self._get('/this-page-does-not-exist', expected_status=404).text
        self.assertIn(FOOTER_MARKER, html)

    def test_internal_links_resolve(self):
        hrefs = {}
        for url in THEME_URLS:
            tree = lxml.html.fromstring(self._get(url).content)
            for href in tree.xpath('//header//a/@href | //main//a/@href | //footer//a/@href'):
                href = href.split('#')[0]
                if href.startswith('/') and not href.startswith('//'):
                    hrefs.setdefault(href, url)
        self.assertTrue(hrefs)
        for href, found_on in sorted(hrefs.items()):
            status = self.url_open(href, allow_redirects=True).status_code
            self.assertEqual(status, 200, f"Link {href} on {found_on} is broken")

    def test_shop_lists_only_bangla_bazar_products(self):
        html = self._get('/shop?search=BB+Test').text
        self.assertIn(self.rice.name, html)
        self.assertNotIn(self.foreign_product.name, html, "Another company's product is sold on Bangla Bazar")
        self._get(self.rice.website_url)

    def test_home_new_arrivals_show_bangla_products(self):
        cards = self.make_jsonrpc_request('/website/snippet/filters', {
            'filter_id': self.env.ref('website_sale.dynamic_filter_newest_products').id,
            'template_key': 'website_sale.dynamic_filter_template_product_product_products_item',
            'limit': 16,
            'search_domain': [],
            'with_sample': False,
        })
        html = ''.join(cards)
        self.assertIn(self.rice.name, html, "New arrivals must list published Bangla Bazar products")
        self.assertNotIn(self.foreign_product.name, html, "New arrivals must not list another company's products")

    def test_sitemap_lists_bangla_pages(self):
        sitemap = self._get('/sitemap.xml').text
        for url in ('/about-us', '/contactus', '/shop'):
            self.assertIn(url, sitemap)
        self.assertNotIn('/contactus-thank-you', sitemap, "The thank-you page must not be indexed")

    def test_other_website_untouched(self):
        # Requests to another host resolve to the default (clinic) website.
        html = self._get('/', host='localhost').text
        self.assertNotIn(HEADER_MARKER, html)
        self.assertNotIn(FOOTER_MARKER, html)
        tree = lxml.html.fromstring(html)
        for cart in tree.xpath('//li[contains(@class, "o_wsale_my_cart")]'):
            self.assertIn('d-none', cart.get('class'), "The clinic website shows an eCommerce cart")
        self.assertFalse(tree.xpath('//header//a[@href="/shop"]'), "The clinic website shows a Shop link")
        shop = self.url_open(f'http://localhost:{self.port}/shop?search=BB+Test').text
        self.assertNotIn(self.rice.name, shop, "Bangla Bazar products are sold on the clinic website")

    def test_guest_checkout(self):
        provider = self.env['payment.provider'].search([
            ('code', '=', 'custom'),
            ('custom_mode', '=', 'wire_transfer'),
            ('company_id', '=', self.company.id),
        ], limit=1)
        if not provider:
            self.skipTest("No wire transfer provider for Bangla Bazar")
        provider.write({'state': 'enabled', 'is_published': True})

        self.start_tour('/', 'bangla_bazar_guest_checkout', timeout=300)

        order = self.env['sale.order'].search([
            ('partner_id.email', '=', 'rahima.checkout@example.com'),
        ])
        self.assertEqual(len(order), 1)
        self.assertEqual(order.website_id, self.website)
        self.assertEqual(order.company_id, self.company)
        self.assertEqual(order.currency_id, self.company.currency_id, "Orders must be in the company currency (BDT)")
        product_lines = order.order_line.filtered(lambda line: not line.is_delivery)
        self.assertEqual(product_lines.product_id.product_tmpl_id, self.rice)
        self.assertTrue(order.carrier_id, "A delivery method must be applied at checkout")
        self.assertEqual(order.partner_shipping_id.country_id.code, 'BD')
        self.assertEqual(order.transaction_ids.state, 'pending')
        self.assertEqual(order.warehouse_id.company_id, self.company)
