import os
from celery import Celery
from celery.schedules import crontab

# Устанавливаем переменную окружения для настроек Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'NewsPaper.settings')

# Создаем экземпляр приложения Celery
app = Celery('NewsPaper')

# Загружаем конфигурацию из настроек Django
app.config_from_object('django.conf:settings', namespace='CELERY')

# Автоматически обнаруживаем задачи в файлах tasks.py каждого приложения
app.autodiscover_tasks()

# Настройка периодических задач для юнита
app.conf.beat_schedule = {
    # Еженедельная рассылка каждый понедельник в 8:00 утра
    'weekly_newsletter_monday_8am': {
        'task': 'news.tasks.send_weekly_newsletter',
        'schedule': crontab(hour=8, minute=0, day_of_week='monday'),
        'args': (),
    },
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
