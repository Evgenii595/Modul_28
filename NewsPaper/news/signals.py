from allauth.account.signals import user_signed_up
from django.dispatch import receiver
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from django.db.models.signals import post_save
from .models import Post
from .tasks import send_notification_to_subscribers

@receiver(user_signed_up)
def send_welcome_email(request, user, **kwargs):
    subject = 'Добро пожаловать на News Portal!'
    html_message = render_to_string('emails/welcome.html', {'user': user})
    try:
        send_mail(
            subject=subject,
            message='',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        print(f'Приветственное письмо отправлено {user.email}')
    except Exception as e:
        print(f'Ошибка отправки приветственного письма {user.email}: {e}')


@receiver(post_save, sender=Post)
def notify_subscribers_new_post(sender, instance, created, **kwargs):
    """
    Отправляет уведомления подписчикам категории при создании новой новости
    Использует Celery для асинхронной отправки
    """
    if created:  # Только при создании новой новости
        # Запускаем задачу Celery для асинхронной отправки уведомлений
        send_notification_to_subscribers.delay(instance.id)
        print(f'Задача отправки уведомлений о новой новости "{instance.title}" добавлена в очередь Celery')
