from django import template
from django.template.defaultfilters import stringfilter

register = template.Library()

# Список нецензурных слов (можно расширить)
CENSORED_WORDS = [
    'редиска',
    'дурак',
    'идиот',
    'придурок',
    'дебил',
    'тупица',
    'болван',
    'кретин',
    'идиотка',
    'дура',
    'дурочка',
    'придурки',
    'дебилы',
    'тупицы',
    'болваны',
    'кретины',
]

@register.filter()
@stringfilter
def censor(value):
    """
    Фильтр для цензурирования нецензурных слов.
    Заменяет нецензурные слова на звездочки.
    
    Пример использования:
    {{ post.text|censor }}
    {{ post.title|censor }}
    """
    if not isinstance(value, str):
        raise ValueError("Фильтр censor может применяться только к строкам")
    
    result = value
    
    for word in CENSORED_WORDS:
        # Заменяем слово в любом регистре
        # Используем регулярные выражения для точного поиска слов
        import re
        
        # Создаем паттерн для поиска слова с учетом регистра
        pattern = re.compile(r'\b' + re.escape(word) + r'\b', re.IGNORECASE)
        
        # Заменяем слово на звездочки
        replacement = word[0] + '*' * (len(word) - 1)
        result = pattern.sub(replacement, result)
    
    return result


@register.filter(name='addclass')
def addclass(field, css):
    """
    Фильтр для добавления CSS-классов к полям формы.
    
    Пример использования:
    {{ form.field|addclass:"form-control" }}
    """
    return field.as_widget(attrs={"class": css})


