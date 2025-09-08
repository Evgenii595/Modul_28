import django_filters
from django_filters import DateFilter
from django.forms import DateInput
from .models import Post


class PostFilter(django_filters.FilterSet):
    # Фильтр по названию (поиск по частичному совпадению)
    title = django_filters.CharFilter(
        lookup_expr='icontains',
        label='Название содержит'
    )
    
    # Фильтр по имени автора
    author = django_filters.CharFilter(
        field_name='author__user__username',
        lookup_expr='icontains',
        label='Имя автора содержит'
    )
    
    # Фильтр по дате (позже указанной даты)
    date_after = DateFilter(
        field_name='created_at',
        lookup_expr='gte',
        label='Дата публикации позже',
        widget=DateInput(attrs={'type': 'date'})
    )
    
    class Meta:
        model = Post
        fields = {
            'title': ['icontains'],
            'author__user__username': ['icontains'],
            'created_at': ['gte'],
        }
