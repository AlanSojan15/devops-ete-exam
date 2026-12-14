"""
Cats vs Dogs — demo web application for the DevOps End Trimester Exam.

This is intentionally NOT a real ML model. It simulates an image
classification service (random "cat"/"dog" prediction with a
configurable failure rate) so that:
  - Task 1a/1b: has something real to deploy, scale, and configure
    via ConfigMap/Secret.
  - Task 2a: has something real for a CI/CD pipeline to build, test,
    publish and deploy.
  - Task 2b: exposes Prometheus metrics and a failure knob so an
    alert can genuinely fire and be demonstrated on a dashboard.
"""
import os
import random
import time

from flask import Flask, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)

app = Flask(__name__)

APP_VERSION = os.environ.get("APP_VERSION", "dev")
# --- ConfigMap-driven, non-sensitive config (Task 1b.3) ---
APP_MODE = os.environ.get("APP_MODE", "production")
MODEL_VERSION = os.environ.get("MODEL_VERSION", "v1")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
# Failure-injection knob used to trigger the alert in Task 2b.4
CLASSIFY_FAILURE_RATE = float(os.environ.get("CLASSIFY_FAILURE_RATE", "0.1"))
# --- Secret-driven, sensitive config (Task 1b.4) — never returned by any endpoint ---
DB_USERNAME = os.environ.get("DB_USERNAME")
DB_PASSWORD = os.environ.get("DB_PASSWORD")

REQUEST_COUNT = Counter(
    "app_requests_total", "Total HTTP requests", ["endpoint", "method", "status"]
)
REQUEST_LATENCY = Histogram(
    "app_request_latency_seconds", "Request latency in seconds", ["endpoint"]
)
CLASSIFY_COUNT = Counter(
    "app_classifications_total", "Total image classifications", ["result"]
)


@app.before_request
def _start_timer():
    request._start_time = time.time()


@app.after_request
def _record_metrics(response):
    elapsed = time.time() - getattr(request, "_start_time", time.time())
    endpoint = request.path
    REQUEST_LATENCY.labels(endpoint=endpoint).observe(elapsed)
    REQUEST_COUNT.labels(
        endpoint=endpoint, method=request.method, status=response.status_code
    ).inc()
    return response


@app.route("/")
def home():
    return jsonify(
        message="Cats vs Dogs classifier service",
        version=APP_VERSION,
        model_version=MODEL_VERSION,
        pod=os.environ.get("HOSTNAME", "unknown"),
    )


@app.route("/health")
def health():
    """Liveness probe."""
    return jsonify(status="alive"), 200


@app.route("/ready")
def ready():
    """Readiness probe."""
    return jsonify(status="ready"), 200


@app.route("/config")
def config():
    """Shows the non-sensitive config injected via ConfigMap (Task 1b.3)."""
    return jsonify(app_mode=APP_MODE, model_version=MODEL_VERSION, log_level=LOG_LEVEL)


@app.route("/secret-check")
def secret_check():
    """
    Confirms the Secret (Task 1b.4) was mounted/injected, WITHOUT ever
    printing the credential value itself.
    """
    return jsonify(
        db_username_configured=bool(DB_USERNAME),
        db_password_configured=bool(DB_PASSWORD),
    )


@app.route("/classify", methods=["POST"])
def classify():
    """
    Simulated cat/dog classifier.
    Fails CLASSIFY_FAILURE_RATE of the time, to give the alert rule in
    Task 2b something real to fire on.
    """
    if random.random() < CLASSIFY_FAILURE_RATE:
        CLASSIFY_COUNT.labels(result="error").inc()
        return jsonify(error="classification failed, model timeout"), 500

    label = random.choice(["cat", "dog"])
    confidence = round(random.uniform(0.75, 0.99), 2)
    CLASSIFY_COUNT.labels(result=label).inc()
    return jsonify(label=label, confidence=confidence)


@app.route("/load/<int:n>")
def generate_load(n):
    """Fires n simulated classification requests, for demo/dashboard traffic."""
    n = max(1, min(n, 500))
    results = {"cat": 0, "dog": 0, "error": 0}
    for _ in range(n):
        if random.random() < CLASSIFY_FAILURE_RATE:
            results["error"] += 1
            CLASSIFY_COUNT.labels(result="error").inc()
        else:
            label = random.choice(["cat", "dog"])
            results[label] += 1
            CLASSIFY_COUNT.labels(result=label).inc()
    return jsonify(requests_fired=n, results=results)


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
