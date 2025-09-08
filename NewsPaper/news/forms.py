from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
from .models import Post


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'text', 'categories']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 10}),
            'categories': forms.SelectMultiple(attrs={'class': 'form-control'}),
        }
        labels = {
            'title': 'Заголовок',
            'text': 'Текст статьи',
            'categories': 'Категории',
        }
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Проверяем количество новостей пользователя за последние 24 часа
        if self.instance.pk is None:  # Только для новых постов
            user = self.initial.get('user') if hasattr(self, 'initial') else None
            if user and hasattr(user, 'author'):
                # Получаем время 24 часа назад
                yesterday = timezone.now() - timedelta(days=1)
                
                # Подсчитываем количество постов пользователя за последние 24 часа
                posts_count = Post.objects.filter(
                    author=user.author,
                    created_at__gte=yesterday
                ).count()
                
                if posts_count >= 3:
                    raise ValidationError(
                        'Вы уже опубликовали максимальное количество новостей (3) за последние 24 часа. '
                        'Попробуйте завтра или удалите одну из существующих новостей.'
                    )
        
        return cleaned_data








