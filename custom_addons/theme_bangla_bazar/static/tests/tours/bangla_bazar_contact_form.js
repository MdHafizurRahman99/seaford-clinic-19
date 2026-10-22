import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("bangla_bazar_contact_form", {
    url: "/contactus",
    steps: () => [
        {
            content: "Accept cookies, like a first-time visitor",
            trigger: "a#cookies-consent-all",
            run: "click",
        },
        {
            content: "Fill name",
            trigger: "#contactus_form input[name=name]",
            run: "edit Karim Ahmed",
        },
        {
            trigger: "#contactus_form input[name=phone]",
            run: "edit 01811000000",
        },
        {
            trigger: "#contactus_form input[name=email_from]",
            run: "edit karim.contact@example.com",
        },
        {
            trigger: "#contactus_form input[name=company]",
            run: "edit Rahman Traders",
        },
        {
            trigger: "#contactus_form input[name=subject]",
            run: "edit Delivery time to Mirpur",
        },
        {
            trigger: "#contactus_form textarea[name=description]",
            run: "edit How long does delivery to Mirpur take?",
        },
        {
            content: "Send the message",
            trigger: "#contactus_form .s_website_form_send",
            run: "click",
            expectUnloadPage: true,
        },
        {
            content: "Thank-you page is shown",
            trigger: "h1:contains(Thank You)",
        },
    ],
});
