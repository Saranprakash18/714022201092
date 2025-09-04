import os
from django.core.management.base import BaseCommand
from django.conf import settings

class Command(BaseCommand):
    help = 'Initialize the logs directory'
    
    def handle(self, *args, **options):
        log_dir = os.path.join(settings.BASE_DIR, 'logs')
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created logs directory at {log_dir}')
            )
        else:
            self.stdout.write(
                self.style.WARNING(f'Logs directory already exists at {log_dir}')
            )