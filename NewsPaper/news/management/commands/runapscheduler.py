import logging
from django.conf import settings
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from django.core.management.base import BaseCommand
from django_apscheduler.jobstores import DjangoJobStore
from django_apscheduler.models import DjangoJobExecution
from django.core.mail import send_mail
from django.contrib.auth import get_user_model
from news.models import Post, Category
from django.utils import timezone

logger = logging.getLogger(__name__)

# Задача: отправлять подборку новых статей за неделю подписчикам

def weekly_newsletter():
    now = timezone.now()
    week_ago = now - timezone.timedelta(days=7)
    categories = Category.objects.all()
    logger.info(f"[weekly_newsletter] Запуск рассылки. Всего категорий: {categories.count()}")
    for category in categories:
        posts = Post.objects.filter(categories=category, created_at__gte=week_ago)
        logger.info(f"[weekly_newsletter] Категория: {category.name}, новых постов: {posts.count()}")
        if not posts.exists():
            continue
        subscribers = category.subscribers.all()
        logger.info(f"[weekly_newsletter] Подписчиков: {subscribers.count()}")
        if not subscribers:
            continue
        subject = f"Новые статьи в категории '{category.name}' за неделю"
        message = ""
        for post in posts:
            message += f"- {post.title}: http://127.0.0.1:8000/news/{post.pk}/\n"
        for user in subscribers:
            try:
                logger.info(f"[weekly_newsletter] Отправка письма {user.email}")
                send_mail(
                    subject,
                    message or 'Нет новых статей за неделю.',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                )
                logger.info(f"[weekly_newsletter] Письмо отправлено {user.email}")
            except Exception as e:
                logger.error(f"[weekly_newsletter] Ошибка отправки {user.email}: {e}")

# Очистка старых задач

def delete_old_job_executions(max_age=604_800):
    DjangoJobExecution.objects.delete_old_job_executions(max_age)

class Command(BaseCommand):
    help = "Runs apscheduler."

    def handle(self, *args, **options):
        scheduler = BlockingScheduler(timezone=settings.TIME_ZONE)
        scheduler.add_jobstore(DjangoJobStore(), "default")

        scheduler.add_job(
            weekly_newsletter,
            trigger=CronTrigger(day_of_week="mon", hour="08", minute="00"),  # Каждый понедельник в 8:00
            id="weekly_newsletter",
            max_instances=3,
            replace_existing=True,
        )
        logger.info("Added job 'weekly_newsletter'.")



        scheduler.add_job(
            delete_old_job_executions,
            trigger=CronTrigger(day_of_week="mon", hour="00", minute="00"),
            id="delete_old_job_executions",
            max_instances=3,
            replace_existing=True,
        )
        logger.info("Added weekly job: 'delete_old_job_executions'.")

        try:
            logger.info("Starting scheduler...")
            scheduler.start()
        except KeyboardInterrupt:
            logger.info("Stopping scheduler...")
            scheduler.shutdown()
            logger.info("Scheduler shut down successfully!")
