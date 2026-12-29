from django.core.management.base import BaseCommand
from learning.expansion import LEVELS, load


class Command(BaseCommand):
    help = "Import curriculum packs (50 for vocabulary, 20 for speaking, 10 for study sets and writing)"
    series = ("course","guides","grammar","words","reading","writing","listening","speaking","ielts")

    def add_arguments(self, parser):
        parser.add_argument("--series", choices=self.series)
        parser.add_argument("--level", choices=LEVELS)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, **opts):
        for series in ([opts["series"]] if opts["series"] else self.series):
            for level in ([opts["level"]] if opts["level"] else LEVELS):
                total,created = load(series,level,opts["dry_run"])
                if total:
                    action = "rolled back" if opts["dry_run"] else ("enriched" if series=="guides" else "created")
                    self.stdout.write(f"{series} {level}: {total} verified, {created} {action}")
