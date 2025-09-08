from django.core.management.base import BaseCommand, CommandError
from news.models import Post, Category


class Command(BaseCommand):
    help = 'Удаляет все новости из указанной категории'

    def add_arguments(self, parser):
        parser.add_argument('category', type=str, help='Название категории для удаления новостей')

    def handle(self, *args, **options):
        category_name = options['category']
        
        # Запрашиваем подтверждение у пользователя
        answer = input(f'Вы правда хотите удалить все новости в категории "{category_name}"? yes/no: ')
        
        if answer.lower() != 'yes':
            self.stdout.write(self.style.ERROR('Операция отменена'))
            return
            
        try:
            # Ищем категорию по имени
            category = Category.objects.get(name=category_name)
            
            # Получаем все посты в этой категории
            posts_in_category = Post.objects.filter(categories=category)
            posts_count = posts_in_category.count()
            
            if posts_count == 0:
                self.stdout.write(self.style.WARNING(f'В категории "{category_name}" нет новостей для удаления'))
                return
            
            # Удаляем все посты в категории
            deleted_count, _ = posts_in_category.delete()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Успешно удалено {deleted_count} новостей из категории "{category_name}"'
                )
            )
            
        except Category.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'Категория "{category_name}" не найдена')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Произошла ошибка при удалении: {str(e)}')
            )
