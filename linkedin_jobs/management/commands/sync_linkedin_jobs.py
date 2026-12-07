from django.core.management.base import BaseCommand, CommandError





class Command(BaseCommand):
    help = "Load job listings from the configured provider (LINKEDIN_JOBS_PROVIDER in .env)."

    def handle(self, *args, **options):
        try:
            provider = get_provider()
            items = provider.fetch()
        except ProviderError as exc:
            raise CommandError(str(exc))
        if not items:
            self.stdout.write(f"Provider '{provider.source}' returned no jobs "
                              "(for 'manual', add jobs in Django admin).")
            return
        created = updated = 0
        seen = []
        for item in items:
            _, was_created = ExternalJob.objects.update_or_create(
                source=provider.source, external_id=item.external_id, defaults=item.as_fields())
            seen.append(item.external_id)
            created += was_created
            updated += not was_created
        ExternalJob.objects.filter(source=provider.source).exclude(external_id__in=seen).update(is_active=False)
        self.stdout.write(self.style.SUCCESS(
            f"{provider.source}: {created} created, {updated} updated. Missing listings were deactivated."))