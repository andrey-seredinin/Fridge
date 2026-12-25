import time

from fridge.core.celery import celery_app


@celery_app.task
def demo_task():
    print("Задача началась")
    time.sleep(3)
    print("Задача закончилась")
    return "Задача закончена"