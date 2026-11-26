import werkzeug.exceptions

from odoo import models
from odoo.addons.base.models.ir_model import MODULE_UNINSTALL_FLAG

# Module-level constant, not a class attribute: both clinic themes inherit
# ir.module.module, so a class attribute with the same name in each module
# is overridden by whichever module loads last.
EAST_THEME_NAME = 'theme_medical_clinic_east'


class IrModuleModule(models.Model):
    _inherit = 'ir.module.module'

    def write(self, vals):
        modules_to_rebind = self.browse()
        if vals.get('state') == 'installed':
            modules_to_rebind = self.filtered(
                lambda mod: mod.name == EAST_THEME_NAME and mod.state in ('to install', 'to upgrade')
            )

        result = super().write(vals)

        if modules_to_rebind:
            website_model = self.env['website'].sudo().with_context(active_test=False)
            websites = website_model.search([('theme_id', 'in', modules_to_rebind.ids)])
            if websites:
                theme_utils = self.env['theme.utils']
                for website in websites:
                    theme_utils.with_context(website_id=website.id)._post_copy(website.theme_id)

        return result

    def _theme_cleanup(self, model_name, website):
        """Keep this theme's page views when the theme is upgraded.

        website's cleanup deletes every ``theme_medical_clinic_east.*`` view
        bound to the website that has no ``theme_template_id``. Our pages are
        bound to their website by ``_bind_module_pages_and_menus``, so their
        views match and would be deleted (with their pages) on every upgrade.
        Same as the standard cleanup, but views used by a website page are kept.
        Only during install/upgrade; removing or switching the theme on a
        website (state 'installed') keeps the standard behaviour.
        """
        if (self.name != EAST_THEME_NAME or model_name != 'ir.ui.view'
                or self.state not in ('to install', 'to upgrade')):
            return super()._theme_cleanup(model_name, website)
        if not self.env.user.has_group('website.group_website_restricted_editor'):
            raise werkzeug.exceptions.Forbidden()
        self.ensure_one()
        orphans = self.env['ir.ui.view'].sudo().with_context(
            active_test=False, **{MODULE_UNINSTALL_FLAG: True}
        ).search([
            ('key', '=like', self.name + '.%'),
            ('website_id', '=', website.id),
            ('theme_template_id', '=', False),
            ('page_ids', '=', False),
        ])
        orphans.unlink()
