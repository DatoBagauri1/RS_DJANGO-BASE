from django.core.management.base import BaseCommand
from app.utils import sync_menu_from_json


class Command(BaseCommand):
    help = 'Import menu items from app/data/menu.json and synchronize Category and Product models.'

    def handle(self, *args, **options):
        sync_menu_from_json()
        self.stdout.write(self.style.SUCCESS('Menu JSON synchronized to database.'))
