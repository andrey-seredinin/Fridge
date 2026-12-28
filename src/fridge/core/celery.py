from celery import Celery

celery_app = Celery(
    "fridge",
    # Хранение задач в отдельном месте Redis
    broker="redis://localhost:6379/1",
    # Хранение задач отложенных
    include=["fridge.tasks.demo"],
    # Хранение результатов отложенных задач
    backend="redis://localhost:6379/2"
)

# Отображение worker выполняет задачу
celery_app.conf.update(
    task_track_started=True
)
