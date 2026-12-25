from celery import Celery

celery_app = Celery(
    "fridge",
    broker="redis://localhost:6379/1",
    include=["fridge.tasks.demo"],
    backend="redis://localhost:6379/2"
)
