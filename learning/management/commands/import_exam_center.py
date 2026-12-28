"""Re-run the idempotent examination-center seed against the live database."""
from django.apps import apps
from django.core.management.base import BaseCommand, CommandError

from learning import exam_seed


class Command(BaseCommand):
    help = "Import or refresh examination-center categories, papers and bank questions."

    def add_arguments(self, parser):
        parser.add_argument("--skip-validation", action="store_true",
                            help="Skip the blueprint coverage check (not recommended).")

    def handle(self, *args, **options):
        try:
            stats = exam_seed.seed(apps, validate=not options["skip_validation"])
        except ValueError as error:
            raise CommandError(str(error)) from error
        self.stdout.write(self.style.SUCCESS(
            f"Exam center ready: {stats['categories']} categories, {stats['papers']} papers, "
            f"{stats['questions']} unique bank questions "
            f"({stats['created']} created, {stats['updated']} existing kept/updated, "
            f"{stats.get('retired', 0)} superseded retired)."))
