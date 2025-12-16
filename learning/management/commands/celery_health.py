# management/commands/celery_health.py
from django.core.management.base import BaseCommand
from celery import current_app

class Command(BaseCommand):
    help = 'Check Celery health'

    def handle(self, *args, **options):
        inspect = current_app.control.inspect()
        
        # Check workers
        stats = inspect.stats()
        if not stats:
            self.stdout.write(self.style.ERROR('No workers available'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'Workers active: {len(stats)}'))
        
        # Check queues
        active = inspect.active()
        if active:
            total_tasks = sum(len(tasks) for tasks in active.values())
            self.stdout.write(self.style.SUCCESS(f'Active tasks: {total_tasks}'))
        
        # Test task execution
        result = current_app.send_task('celery.health_check')
        try:
            result.get(timeout=10)
            self.stdout.write(self.style.SUCCESS('Task execution: OK'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Task execution failed: {e}'))