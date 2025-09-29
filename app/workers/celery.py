from celery import Celery, Task
from config import settings
from celery.schedules import crontab
from flask import Flask

def celery_init_app(app: Flask) -> Celery:
    class FlaskTask(Task):
        def __call__(self, *args: object, **kwargs: object) -> object:
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app = Celery(
        'Zappy-Health-Backend',
        task_cls=FlaskTask,
        result_backend=settings.CELERY_RESULT_BACKEND,  # Corrected setting name
        broker_url=settings.CELERY_BROKER_URL,          # Corrected setting name
        broker_connection_retry_on_startup=settings.CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP,
        include=['app.workers.jobs.practice_better_job', 'app.workers.jobs.google_sheet_job', 'app.workers.jobs.ghl_job']
    )
    celery_app.conf.update(
        result_expires=3600,
        beat_schedule={
            'run-task-every-day-save-and-update-client-records': {
                'task': 'app.workers.jobs.practice_better_job.save_clients_to_db',
                'schedule': crontab(hour='*/2', minute=0),  # Executes every 2 hours at the start of the hour
            },
            'run-task-every-day-save-and-update-client-tags': {
                'task': 'app.workers.jobs.practice_better_job.get_tags',
                'schedule': crontab(hour=10, minute=0),  # Executes every day at 10:00 AM
            },
            'run-task-every-day-at-11-utc-send-followup-reminders': {
                'task': 'app.workers.jobs.sms_job.send_upcoming_and_reminder_email_and_sms',
                'schedule': crontab(hour=13, minute=0),  # Executes every day at 11:00 AM
            },
            'run-daily-invoice-reminder_16': {
                'task': 'app.workers.jobs.invoice_reminder_job.trigger_reminder_job',  # adjust path if needed
                'schedule': crontab(hour=16, minute=0),  # 4 PM (UTC by default)
            },
            'run-daily-invoice-reminder_18': {
                'task': 'app.workers.jobs.invoice_reminder_job.trigger_reminder_job',  # adjust path if needed
                'schedule': crontab(hour=18, minute=0),  # 4 PM (UTC by default)
            },
            'run-task-every-day': {
                'task': 'app.workers.jobs.practice_better_job.save_sessions_to_db',
                'schedule': crontab(hour=11, minute=30),  # Executes every day at 11:30 AM
            },
            'run-task-every-hour': {
                'task': 'app.workers.jobs.practice_better_job.save_form_requests_to_db',
                'schedule': crontab(minute=0),  # Executes every hour at the start of the hour
            },
            'run-task-every-day-at-8-utc': {
                'task': 'app.workers.jobs.practice_better_job.save_form_requests_to_db',
                'schedule': crontab(hour=8, minute=0),  # Executes every day at 8:00 AM
            },
            'run-task-every-4-hours-for-invoices': {
                'task': 'app.workers.jobs.practice_better_job.invoice_automation',
                'schedule': crontab(minute=0, hour=[4, 8, 20]),  # Excludes 5-7 AM and 5-7 PM IST
            },
            'run-task-every-4-hours-for-ic-association': {
                'task': 'app.workers.jobs.practice_better_job.associate_ic_invoice_job',
                'schedule': crontab(minute=0, hour='*/4'),  # Executes every 4 hours at the start of the hour
            },
            'run-task-every-20-hour': {
                'task': 'app.workers.jobs.ghl_job.refresh_access_token',
                'schedule': crontab(hour='0,20', minute=0),  # Executes every 20 hour
            },
            'run-task-every-19-minute': {
                'task': 'app.workers.jobs.practice_better_job.refresh_pb_token',
                'schedule': crontab(minute='*/15'),  # Executes every 19th minute
            },
            'run-task-every-3-hours-ups': {
                'task': 'app.workers.jobs.ups_tracking_job.refresh_ups_token_job',
                'schedule': crontab(hour='*/3', minute=0),  # Executes every 3 hours at the start of the hour
            },
        },
    )
    TaskBase = celery_app.Task
    class ContextTask(TaskBase):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return TaskBase.__call__(self, *args, **kwargs)

    celery_app.Task = ContextTask
    celery_app.set_default()
    app.extensions["celery"] = celery_app
    return celery_app