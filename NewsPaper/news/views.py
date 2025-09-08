
import logging
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from .models import Post, Category
from django.shortcuts import render, redirect
from .filters import PostFilter
from .forms import PostForm
from django.contrib.auth.models import Group


# Получаем логгер для views
logger = logging.getLogger('django')
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail

from django.views.decorators.csrf import csrf_exempt
from .tasks import send_notification_to_subscribers
from django.http import JsonResponse
from django.core.cache import cache

class PostList(ListView):
    # Указываем модель, объекты которой мы будем выводить
    model = Post
    # Поле, которое будет использоваться для сортировки объектов
    # Сортируем от новых к старым (знак минус означает обратный порядок)
    ordering = '-created_at'
    # Указываем имя шаблона, в котором будут все инструкции о том,
    # как именно пользователю должны быть показаны наши объекты
    template_name = 'news/posts_list_simple.html'
    # Это имя списка, в котором будут лежать все объекты.
    # Его надо указать, чтобы обратиться к списку объектов в html-шаблоне.
    context_object_name = 'posts'
    # Количество новостей на одной странице
    paginate_by = 10
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            context['is_not_author'] = not self.request.user.groups.filter(name='authors').exists()
            logger.info(f'Пользователь {self.request.user.username} просматривает список постов')
        else:
            logger.info('Анонимный пользователь просматривает список постов')
        return context


class PostDetail(DetailView):
    # Модель всё та же, но мы хотим получать информацию по отдельному товару
    model = Post
    # Используем другой шаблон — post_detail.html
    template_name = 'news/post_detail.html'
    # Название объекта, в котором будет выбранный пользователем продукт
    context_object_name = 'post'

    def get_object(self, *args, **kwargs):  # переопределяем метод получения объекта
        obj = cache.get(f'post-{self.kwargs["pk"]}', None)  # кэш очень похож на словарь, и метод get действует так же. Он забирает значение по ключу, если его нет, то забирает None.

        # если объекта нет в кэше, то получаем его и записываем в кэш
        if not obj:
            obj = super().get_object(queryset=self.model.objects.all())
            cache.set(f'post-{self.kwargs["pk"]}', obj)

        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            post: Post = context['post']
            # Соберём список категорий поста, на которые пользователь ещё не подписан
            not_subscribed = []
            for category in post.categories.all():
                if not category.subscribers.filter(id=self.request.user.id).exists():
                    not_subscribed.append(category)
            context['not_subscribed_categories'] = not_subscribed
        return context


class PostSearch(ListView):
    model = Post
    ordering = '-created_at'
    template_name = 'news/search.html'
    context_object_name = 'posts'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filterset = PostFilter(self.request.GET, queryset)
        return self.filterset.qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filterset'] = self.filterset
        return context


# Базовый класс для создания
class PostCreateBase(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    form_class = PostForm
    model = Post
    template_name = 'news/post_edit.html'
    success_url = reverse_lazy('posts_list')
    permission_required = ('news.add_post',)
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['initial'] = {'user': self.request.user}
        return kwargs
    
    def form_valid(self, form):
        post = form.save(commit=False)
        post.author = self.request.user.author
        # Тип поста будет установлен в дочерних классах
        logger.info(f'Пользователь {self.request.user.username} создает новый пост: {post.title}')
        return super().form_valid(form)


# Создание новости
class NewsCreate(PostCreateBase):
    def form_valid(self, form):
        post = form.save(commit=False)
        post.author = self.request.user.author
        post.post_type = 'NW'  # Новость
        return super().form_valid(form)


# Создание статьи
class ArticleCreate(PostCreateBase):
    def form_valid(self, form):
        post = form.save(commit=False)
        post.author = self.request.user.author
        post.post_type = 'AR'  # Статья
        return super().form_valid(form)


# Базовый класс для редактирования
class PostUpdateBase(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    form_class = PostForm
    model = Post
    template_name = 'news/post_edit.html'
    success_url = reverse_lazy('posts_list')
    permission_required = ('news.change_post',)


# Редактирование новости
class NewsUpdate(PostUpdateBase):
    def get_queryset(self):
        return Post.objects.filter(post_type='NW')


# Редактирование статьи
class ArticleUpdate(PostUpdateBase):
    def get_queryset(self):
        return Post.objects.filter(post_type='AR')


# Базовый класс для удаления
class PostDeleteBase(LoginRequiredMixin, DeleteView):
    model = Post
    template_name = 'news/post_delete.html'
    success_url = reverse_lazy('posts_list')


# Удаление новости
class NewsDelete(PostDeleteBase):
    def get_queryset(self):
        return Post.objects.filter(post_type='NW')


# Удаление статьи
class ArticleDelete(PostDeleteBase):
    def get_queryset(self):
        return Post.objects.filter(post_type='AR')


# Функция для добавления пользователя в группу authors
@login_required
def upgrade_to_author(request):
    user = request.user
    authors_group = Group.objects.get(name='authors')
    if not request.user.groups.filter(name='authors').exists():
        authors_group.user_set.add(user)
    return redirect('/news/')


# Подписка на категорию
@login_required
def subscribe_category(request, pk):
    if request.method == 'POST':
        category = Category.objects.get(pk=pk)
        category.subscribers.add(request.user)
        return redirect(request.META.get('HTTP_REFERER', reverse_lazy('posts_list')))
    else:
        # Для GET запроса показываем форму подтверждения
        category = Category.objects.get(pk=pk)
        return render(request, 'news/subscribe_confirm.html', {'category': category})


# Простейшая форма отправки письма через браузер
def mail(request):
    if request.method == 'POST':
        to = request.POST.get('to')
        subject = request.POST.get('subject') or 'Без темы'
        message = request.POST.get('message') or ''
        if to:
            send_mail(subject, message, None, [to])
            return render(request, 'news/mail.html', {
                'success': True,
                'to': to,
            })
    return render(request, 'news/mail.html', {})


# Представление для демонстрации работы с Celery
@login_required
def celery_demo(request):
    """
    Демонстрация работы с Celery - запуск задачи и получение результата
    """
    if request.method == 'POST':
        # Запускаем задачу Celery асинхронно
        task = send_notification_to_subscribers.delay(1)  # ID=1 для демонстрации
        
        return JsonResponse({
            'success': True,
            'task_id': task.id,
            'message': 'Задача отправки уведомлений запущена! Проверьте логи Celery worker.'
        })
    
    return render(request, 'news/celery_demo.html', {})
