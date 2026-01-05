from .tasks import run_scheduler

def enqueue_due_deliveries_now():
    run_scheduler.delay()
