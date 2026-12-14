"""
Scheduled maintenance task (Task 1b.2): simulates a periodic cleanup
of old uploaded images / stale classification logs. Run as a
Kubernetes CronJob using the same application image.
"""
import datetime
import random

if __name__ == "__main__":
    now = datetime.datetime.utcnow().isoformat()
    deleted = random.randint(5, 40)
    print(f"[{now}] data-cleanup: removed {deleted} stale uploaded images")
    print(f"[{now}] data-cleanup: completed successfully")
