from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_cache_table(sender, using="default", **kwargs):
    """
    Create the DatabaseCache table after `migrate` (TD-04 §3.4, NEW-06).

    The login throttle stores failed attempts in the shared database cache. Running this on
    post_migrate means a native `python manage.py migrate` is enough; Compose also runs
    `createcachetable` in docker-entrypoint.sh. The command skips tables that already exist.
    """
    from django.core.management import call_command

    call_command("createcachetable", database=using, verbosity=0)


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "Accounts, Authentication & RBAC"

    def ready(self):
        # Once per migrate run (sender is this app only).
        post_migrate.connect(
            create_cache_table, sender=self, dispatch_uid="accounts.create_cache_table"
        )
