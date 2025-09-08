from django.urls import path
from . import views
from django.views.decorators.cache import cache_page

urlpatterns = [
    # Основные страницы новостей
    path('', cache_page(60 * 5)(views.PostList.as_view()), name='posts_list'),  # кэширование на 5 минут
    path('search/', views.PostSearch.as_view(), name='post_search'),
    path('<int:pk>/', views.PostDetail.as_view(), name='post_detail'),
    
    # Форма отправки письма
    path('mail/', views.mail, name='mail'),
    
    # Новости
    path('create/', views.NewsCreate.as_view(), name='news_create'),
    path('<int:pk>/edit/', views.NewsUpdate.as_view(), name='news_update'),
    path('<int:pk>/delete/', views.NewsDelete.as_view(), name='news_delete'),
    
    # Статьи
    path('articles/create/', views.ArticleCreate.as_view(), name='article_create'),
    path('articles/<int:pk>/edit/', views.ArticleUpdate.as_view(), name='article_update'),
    path('articles/<int:pk>/delete/', views.ArticleDelete.as_view(), name='article_delete'),
    
    # Апгрейд до автора
    path('upgrade/', views.upgrade_to_author, name='upgrade_to_author'),

    # Подписка на категорию
    path('categories/<int:pk>/subscribe/', views.subscribe_category, name='subscribe_category'),
    
    # Демонстрация Celery
    path('celery-demo/', views.celery_demo, name='celery_demo'),
]