import json
import os
import uuid

from django.core.management.base import BaseCommand
from quiz_core.models import Category, SubCategory
from learning.models import Topic  # Adjust 'yourapp' to your app's name

class Command(BaseCommand):
    help = 'Load categories, subcategories, and topics from JSON file'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='learning_structure.json',
            help='Path to the JSON file containing learning structure data'
        )

    def handle(self, *args, **options):
        json_file_path = options['file']

        if not os.path.exists(json_file_path):
            self.stderr.write(self.style.ERROR(f"File not found: {json_file_path}"))
            return

        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.stdout.write(self.style.NOTICE("Starting to load learning structure..."))

        for category_data in data:
            category_name = category_data['name']
            category_obj, created = Category.objects.get_or_create(name=category_name)
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created Category: {category_name}"))
            else:
                self.stdout.write(f"Category exists: {category_name}")

            subcategories = category_data.get('subcategories', [])
            for subcat_data in subcategories:
                subcat_name = subcat_data['name']
                order = subcat_data.get('order', 0)
                subcat_obj, subcat_created = SubCategory.objects.get_or_create(
                    name=subcat_name,
                    category=category_obj,
                    defaults={'order': order}
                )
                if not subcat_created:
                    # Update order if different
                    if subcat_obj.order != order:
                        subcat_obj.order = order
                        subcat_obj.save()
                self.stdout.write(f"  SubCategory: {subcat_name} (order {order})")

                topics = subcat_data.get('topics', [])
                for idx, topic_data in enumerate(topics, start=1):
                    topic_name = topic_data.get('name')
                    topic_description = topic_data.get('description', '')

                    topic_obj, topic_created = Topic.objects.get_or_create(
                        subcategory=subcat_obj,
                        name=topic_name,
                        defaults={
                            'description': topic_description,
                            'order': idx
                        }
                    )
                    if not topic_created:
                        # Update description or order if needed
                        updated = False
                        if topic_obj.description != topic_description:
                            topic_obj.description = topic_description
                            updated = True
                        if topic_obj.order != idx:
                            topic_obj.order = idx
                            updated = True
                        if updated:
                            topic_obj.save()
                    self.stdout.write(f"    Topic: {topic_name} (order {idx})")

        self.stdout.write(self.style.SUCCESS("Finished loading learning structure."))
