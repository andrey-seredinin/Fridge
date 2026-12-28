import time

from fridge.core.celery import celery_app


@celery_app.task
def demo_task():
    print("Задача началась")
    time.sleep(20)
    print("Задача закончилась")
    return "Задача закончена"

@celery_app.task
def demo_fail_task():
    print("Задача началась")
    raise ValueError("Ошибка внешнего сервиса")


# Bind=True Связывание функции с экземпляром задачи Celery
@celery_app.task(bind=True, max_retries=3)
# self позволяет обращаться к механизмам Celery
def retry_fail_task(self):
    # self.request.retries количество уже выполненных попыток
    attempt = self.request.retries + 1
    print(f"Попытка выполнения - {attempt}")
    try:
        if self.request.retries < 2:
            raise ConnectionError("Имитация временной ошибки")

    except ConnectionError as exc:
        # Сообщение Celery об ошибке и запрос повторить через 5 секунд
        raise self.retry(
            exc=exc,
            countdown = 5
        )
    return "Задача завершена"


@celery_app.task(
    bind=True,
    # Автоматически вызывается повтор при ошибке ConnectionError
    autoretry_for=(ConnectionError,),
    max_retries=3,
    # Постепенное увеличение задержки
    retry_backoff=True,
    # Добавление случайности во время задержки
    retry_jitter=False,
)
def demo_auto_retry_fail(self):
    attempt = self.request.retries + 1
    print(f"Попытка выполнения - {attempt}")
    if self.request.retries < 2:
        raise ConnectionError
    return "Задача выполнена"