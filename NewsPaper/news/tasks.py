from celery import shared_task
from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import Post, Category
import logging

logger = logging.getLogger(__name__)

@shared_task
def send_weekly_newsletter():
    """
    Отправка еженедельной рассылки новостей всем подписчикам
    """
    try:
        # Получаем все категории
        categories = Category.objects.all()
        
        for category in categories:
            # Получаем подписчиков категории
            subscribers = category.subscribers.all()
            
            if subscribers.exists():
                # Получаем новости за последнюю неделю
                week_ago = timezone.now() - timedelta(days=7)
                recent_posts = Post.objects.filter(
                    category=category,
                    dateCreation__gte=week_ago
                ).order_by('-dateCreation')[:5]
                
                if recent_posts.exists():
                    # Формируем текст письма
                    subject = f'Еженедельная рассылка новостей: {category.name}'
                    message = f'Здравствуйте! Вот новости за прошедшую неделю в категории "{category.name}":\n\n'
                    
                    for post in recent_posts:
                        message += f'• {post.title}\n'
                        message += f'  {post.text[:100]}...\n\n'
                    
                    message += 'Читайте полные статьи на нашем сайте!'
                    
                    # Отправляем письма всем подписчикам
                    for subscriber in subscribers:
                        send_mail(
                            subject=subject,
                            message=message,
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            recipient_list=[subscriber.email],
                            fail_silently=False,
                        )
                        
                    logger.info(f'Отправлена еженедельная рассылка для категории {category.name}')
                    
    except Exception as e:
        logger.error(f'Ошибка при отправке еженедельной рассылки: {e}')
        raise

@shared_task
def send_notification_to_subscribers(post_id):
    """
    Отправка уведомления о новой статье подписчикам категории
    """
    try:
        post = Post.objects.get(id=post_id)
        category = post.category
        subscribers = category.subscribers.all()
        
        if subscribers.exists():
            subject = f'Новая статья в категории {category.name}'
            message = f'Опубликована новая статья: "{post.title}"\n\n'
            message += f'{post.text[:200]}...\n\n'
            message += 'Читайте полную статью на нашем сайте!'
            
            for subscriber in subscribers:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[subscriber.email],
                    fail_silently=False,
                )
                
            logger.info(f'Отправлены уведомления о новой статье {post.title}')
            
    except Post.DoesNotExist:
        logger.error(f'Статья с ID {post_id} не найдена')
    except Exception as e:
        logger.error(f'Ошибка при отправке уведомлений: {e}')
        raise
