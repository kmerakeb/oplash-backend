# quiz_app/quiz_core/admin.py

from django.contrib import admin
from .models import (
    ForumCategory,
    Thread,
    Post,
    ThreadSubscription,
    PostEditHistory
)

from django.contrib import admin
from .models import Category, SubCategory

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin for Category model."""
    list_display = ['name', 'slug', 'order', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    ordering = ['order', 'name']


@admin.register(SubCategory)
class SubCategoryAdmin(admin.ModelAdmin):
    """Admin for SubCategory model."""
    list_display = ['name', 'category', 'slug', 'order', 'is_active']
    list_filter = ['is_active', 'category']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    autocomplete_fields = ['category']
    ordering = ['category', 'order', 'name']
    
@admin.register(ForumCategory)
class ForumCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')


@admin.register(Thread)
class ThreadAdmin(admin.ModelAdmin):
    list_display = ('title', 'creator', 'category', 'status', 'is_pinned', 'created_at', 'updated_at')
    list_filter = ('status', 'is_pinned', 'category', 'created_at')
    search_fields = ('title', 'creator__username', 'creator__email')
    prepopulated_fields = {'slug': ('title',)}
    raw_id_fields = ('creator',)
    date_hierarchy = 'created_at'
    ordering = ('-is_pinned', '-updated_at')


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('thread', 'author', 'created_at', 'edited_at', 'is_deleted')
    list_filter = ('is_deleted', 'created_at')
    search_fields = ('content', 'author__username')
    raw_id_fields = ('thread', 'author')
    date_hierarchy = 'created_at'


@admin.register(ThreadSubscription)
class ThreadSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'thread', 'subscribed_at')
    list_filter = ('subscribed_at',)
    search_fields = ('user__username', 'thread__title')
    raw_id_fields = ('user', 'thread')
    ordering = ('-subscribed_at',)


@admin.register(PostEditHistory)
class PostEditHistoryAdmin(admin.ModelAdmin):
    list_display = ('post', 'edited_by', 'edited_at')
    raw_id_fields = ('post', 'edited_by')
    date_hierarchy = 'edited_at'
    ordering = ('-edited_at',)
