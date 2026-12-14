"""
One-time background task (Task 1b.1): simulates warming up the
classifier's in-memory cache before the app starts serving real
traffic. Run as a Kubernetes Job using the same application image.
"""
import random
import time

if __name__ == "__main__":
    print("cache-warmup: starting model warm-up job")
    for i in range(1, 11):
        label = random.choice(["cat", "dog"])
        time.sleep(0.2)
        print(f"  warm-up request {i}/10 -> predicted {label}")
    print("cache-warmup: completed successfully")
