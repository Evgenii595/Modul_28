from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import Post, Category, Author, Comment


# Функции для действий в админ-панели
def approve_posts(modeladmin, request, queryset):
    """Одобрить выбранные посты"""
    updated = queryset.update(rating=queryset.first().rating + 1)
    modeladmin.message_user(request, f'Одобрено {updated} постов.')
approve_posts.short_description = 'Одобрить посты'

def reset_rating(modeladmin, request, queryset):
    """Сбросить рейтинг выбранных постов"""
    updated = queryset.update(rating=0)
    modeladmin.message_user(request, f'Рейтинг сброшен для {updated} постов.')
reset_rating.short_description = 'Сбросить рейтинг'

def approve_comments(modeladmin, request, queryset):
    """Одобрить выбранные комментарии"""
    updated = queryset.update(rating=queryset.first().rating + 1)
    modeladmin.message_user(request, f'Одобрено {updated} комментариев.')
approve_comments.short_description = 'Одобрить комментарии'


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'subscribers_count', 'subscribers_list', 'posts_count']
    list_filter = ['name']
    search_fields = ['name']
    filter_horizontal = ['subscribers']
    ordering = ['name']
    
    def subscribers_count(self, obj):
        count = obj.subscribers.count()
        if count > 0:
            return format_html('<span style="color: green;">{}</span>', count)
        return format_html('<span style="color: red;">{}</span>', count)
    subscribers_count.short_description = 'Подписчики'
    subscribers_count.admin_order_field = 'subscribers__count'
    
    def subscribers_list(self, obj):
        subscribers = obj.subscribers.all()[:5]
        if subscribers:
            return ', '.join([f"{sub.username}" for sub in subscribers])
        return 'Нет подписчиков'
    subscribers_list.short_description = 'Подписчики (первые 5)'
    
    def posts_count(self, obj):
        count = Post.objects.filter(categories=obj).count()
        if count > 0:
            return format_html('<span style="color: blue;">{}</span>', count)
        return format_html('<span style="color: gray;">{}</span>', count)
    posts_count.short_description = 'Количество постов'
    posts_count.admin_order_field = 'post__count'


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ['user_info', 'rating', 'posts_count', 'comments_count']
    list_filter = ['rating']
    search_fields = ['user__username', 'user__email', 'user__first_name', 'user__last_name']
    ordering = ['-rating']
    
    def user_info(self, obj):
        return format_html(
            '<strong>{}</strong><br><small>{}</small>',
            obj.user.get_full_name() or obj.user.username,
            obj.user.email
        )
    user_info.short_description = 'Пользователь'
    user_info.admin_order_field = 'user__username'
    
    def posts_count(self, obj):
        count = obj.post_set.count()
        if count > 0:
            return format_html('<span style="color: green;">{}</span>', count)
        return format_html('<span style="color: gray;">{}</span>', count)
    posts_count.short_description = 'Постов'
    posts_count.admin_order_field = 'post__count'
    
    def comments_count(self, obj):
        count = obj.user.comment_set.count()
        if count > 0:
            return format_html('<span style="color: blue;">{}</span>', count)
        return format_html('<span style="color: gray;">{}</span>', count)
    comments_count.short_description = 'Комментариев'
    comments_count.admin_order_field = 'user__comment__count'


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'post_type', 'created_at', 'rating', 'categories_list', 'preview_text']
    list_filter = ['post_type', 'created_at', 'author', 'rating']
    search_fields = ['title', 'text', 'author__user__username', 'categories__name']
    actions = [approve_posts, reset_rating]
    ordering = ['-created_at']
    list_per_page = 25
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'text', 'post_type', 'author')
        }),
        ('Рейтинг', {
            'fields': ('rating',)
        }),
    )
    
    def categories_list(self, obj):
        categories = obj.categories.all()
        if categories:
            return ', '.join([cat.name for cat in categories])
        return 'Без категорий'
    categories_list.short_description = 'Категории'
    
    def preview_text(self, obj):
        preview = obj.preview()
        return format_html('<span title="{}">{}</span>', obj.text, preview)
    preview_text.short_description = 'Превью текста'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('author__user').prefetch_related('categories')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['post_title', 'user', 'created_at', 'rating', 'preview_text']
    list_filter = ['created_at', 'rating', 'post__post_type']
    search_fields = ['text', 'user__username', 'post__title']
    actions = [approve_comments]
    ordering = ['-created_at']
    list_per_page = 25
    
    def post_title(self, obj):
        return format_html(
            '<a href="{}">{}</a>',
            reverse('admin:news_post_change', args=[obj.post.id]),
            obj.post.title[:50] + '...' if len(obj.post.title) > 50 else obj.post.title
        )
    post_title.short_description = 'Пост'
    post_title.admin_order_field = 'post__title'
    
    def preview_text(self, obj):
        preview = obj.text[:100] + '...' if len(obj.text) > 100 else obj.text
        return format_html('<span title="{}">{}</span>', obj.text, preview)
    preview_text.short_description = 'Текст комментария'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'post')
