import { registry } from "@web/core/registry";
import * as tourUtils from "@website_sale/js/tours/tour_utils";

const address = {
    name: "Rahima Begum",
    phone: "01711000000",
    email: "rahima.checkout@example.com",
    street: "12 Lake Road",
    city: "Dhaka",
    zip: "1205",
};

registry.category("web_tour.tours").add("bangla_bazar_guest_checkout", {
    url: "/",
    steps: () => [
        {
            content: "Bangla Bazar header and footer are rendered",
            trigger: "header#top .bb-call-order:visible",
        },
        {
            trigger: "#footer:contains(your trusted online grocery store)",
        },
        {
            content: "Accept cookies, like a first-time visitor",
            trigger: "a#cookies-consent-all",
            run: "click",
        },
        {
            content: "Open the shop from the main menu",
            trigger: "header#top a.nav-link[href='/shop']",
            run: "click",
            expectUnloadPage: true,
        },
        ...tourUtils.searchProduct("BB Test Miniket Rice 5kg", { select: true }),
        {
            content: "Price is shown in Bangladeshi Taka",
            trigger: "#product_detail .product_price:contains(৳)",
        },
        {
            content: "Add to cart",
            trigger: "#product_detail form #add_to_cart",
            run: "click",
        },
        tourUtils.goToCart(),
        {
            trigger: "#cart_products:contains(BB Test Miniket Rice)",
        },
        tourUtils.goToCheckout(),
        {
            content: "Guest fills a Bangladeshi delivery address",
            trigger: "select[name='country_id']",
            run: "selectByLabel Bangladesh",
        },
        ...Object.entries(address).map(([field, value]) => ({
            content: `Fill ${field}`,
            trigger: `form.address_autoformat input[name=${field}]`,
            run: `edit ${value}`,
        })),
        {
            content: "Save the address",
            trigger: "a[name='website_sale_main_button']",
            run: "click",
            expectUnloadPage: true,
        },
        tourUtils.confirmOrder(),
        {
            content: "Pay by wire transfer",
            trigger: 'input[name="o_payment_radio"][data-payment-method-code="wire_transfer"]',
            run: "click",
        },
        ...tourUtils.pay({ expectUnloadPage: true, waitFinalizeYourPayment: true }),
        {
            // The transfer instructions are the provider's own text, so only
            // check that the order confirmation page is reached.
            content: "Order confirmation page is shown",
            trigger: '[name="order_confirmation"]',
            timeout: 30000,
        },
    ],
});
