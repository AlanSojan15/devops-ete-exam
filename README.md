# DevOps (MCA523-5) — End Trimester Exam — Full Solution

This project answers every task on the exam paper:

| Task | What it covers | Where |
|---|---|---|
| 1.a | K8s Deployment + Service, resources, scale, rolling update | `k8s/` |
| 1.b | Job, CronJob, ConfigMap, Secret, Helm chart + upgrade | `workloads/`, `helm/` |
| 2.a | Jenkins CI/CD pipeline (build → test → push → deploy) | `jenkins/Jenkinsfile` |
| 2.b | Prometheus + Alertmanager + Grafana monitoring | `monitoring/` |
| 3 | Separate Node.js + MongoDB app, Git/PR/Actions/Compose | `task3-nodeapp/` (own README) |

The "Cats vs Dogs" app (`app/`) is a Flask service that simulates an
image classifier (random cat/dog prediction with a configurable
failure rate) — enough to be real infrastructure without needing an
actual ML model, and it exposes Prometheus metrics so Task 2b has
something genuine to alert on.

Everything below assumes the same setup you already have working
from the labs: Docker Desktop with Kubernetes enabled (a `kind`
cluster: `desktop-control-plane`, `desktop-worker`, `desktop-worker2`),
and a Jenkins container with the Docker socket and your kubeconfig
mounted in. Run all `kubectl`/`docker`/`helm` commands below directly
in your own PowerShell, not inside the Jenkins container, unless a
step says otherwise.

**Before you start:** replace `<your-dockerhub-username>` everywhere
below (and in `jenkins/Jenkinsfile`) with your real Docker Hub
username, and create a Docker Hub account/repo if you don't have one.

---

## 0. One-time setup

```bash
# from the folder containing this project
cd ete-devops-exam
docker build -t catsdogs-app:v1 ./app
kubectl apply -f k8s/namespace.yaml
```

Load the image into the kind cluster's nodes (they have no internet
access and can't pull from Docker Hub, same as in Labs 7/8):

```bash
docker save catsdogs-app:v1 -o catsdogs-app.tar
foreach ($node in "desktop-control-plane","desktop-worker","desktop-worker2") {
    docker cp catsdogs-app.tar "${node}:/catsdogs-app.tar"
    docker exec $node ctr --namespace k8s.io images import /catsdogs-app.tar
}
```

The `foreach` loop above is PowerShell syntax. If you're running this
from a bash-style shell instead, use:

```bash
for node in desktop-control-plane desktop-worker desktop-worker2; do
  docker cp catsdogs-app.tar ${node}:/catsdogs-app.tar
  docker exec ${node} ctr --namespace k8s.io images import /catsdogs-app.tar
done
```

---

## Task 1.a — Deployment, Service, scaling, rolling update

```bash
kubectl apply -f workloads/configmap.yaml
kubectl apply -f workloads/secret.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml

kubectl get pods -n catsdogs -o wide
kubectl get deployments -n catsdogs
```

**Resource requests/limits** are already set in `k8s/deployment.yaml`
(`cpu: 100m/250m`, `memory: 128Mi/256Mi`) — screenshot
`kubectl describe deployment catsdogs-app -n catsdogs` to show them.

**Scale 2 → 4 replicas:**

```bash
kubectl scale deployment catsdogs-app -n catsdogs --replicas=4
kubectl get pods -n catsdogs -w          # Ctrl+C once all 4 are Running
```

**Rolling update to a new image version:**

```bash
docker build -t catsdogs-app:v2 --build-arg APP_VERSION=v2 ./app
docker save catsdogs-app:v2 -o catsdogs-app-v2.tar
# load into all 3 nodes the same way as above, then:
kubectl set image deployment/catsdogs-app catsdogs-app=catsdogs-app:v2 -n catsdogs
kubectl rollout status deployment/catsdogs-app -n catsdogs
kubectl rollout history deployment/catsdogs-app -n catsdogs
```

**Verify accessibility after the update:**

```bash
kubectl port-forward svc/catsdogs-service 8080:80 -n catsdogs
```

Open `http://localhost:8080/` in a browser (or another terminal:
`curl http://localhost:8080/`) — screenshot the JSON response showing
`"version": "v2"`.

**Submission checklist for 1.a:** `k8s/deployment.yaml`,
`k8s/service.yaml`, output of `kubectl get pods`/`get deployments`,
output of the scale + rollout commands, and the accessibility
screenshot above.

---

## Task 1.b — Job, CronJob, ConfigMap, Secret, Helm

```bash
kubectl apply -f workloads/job.yaml
kubectl apply -f workloads/cronjob.yaml
kubectl get jobs -n catsdogs
kubectl get cronjobs -n catsdogs
kubectl logs job/catsdogs-cache-warmup -n catsdogs
```

ConfigMap/Secret are already applied from Task 1.a (same files,
`workloads/configmap.yaml` and `workloads/secret.yaml`) and injected
into the app via `envFrom` in `k8s/deployment.yaml` — verify with:

```bash
kubectl exec -n catsdogs deploy/catsdogs-app -- env | grep -E "APP_MODE|MODEL_VERSION|DB_USERNAME"
```

**Helm chart** (packages the same app from scratch, independent of
the plain-YAML deployment above — use a different release name so
they don't collide):

```bash
cd helm
helm install catsdogs ./catsdogs-chart -n catsdogs
helm list -n catsdogs
```

**Upgrade after a config change** — edit
`helm/catsdogs-chart/values.yaml`, change `config.logLevel` from
`"INFO"` to `"DEBUG"`, then:

```bash
helm upgrade catsdogs ./catsdogs-chart -n catsdogs
helm history catsdogs -n catsdogs
```

**Submission checklist for 1.b:** `workloads/job.yaml`,
`workloads/cronjob.yaml`, `workloads/configmap.yaml`,
`workloads/secret.yaml`, the `helm/catsdogs-chart/` directory, output
of `kubectl get jobs`/`get cronjobs`, output of `helm list`/`helm
history`.

---

## Task 2.a — Jenkins CI/CD pipeline

1. Push this whole project to a new GitHub repo (see Part A in
   `task3-nodeapp/README.md` for the exact `git` commands).
2. In Jenkins: **New Item → Pipeline**, name it `catsdogs-pipeline`.
3. Under **Pipeline**, set **Definition** to "Pipeline script from
   SCM", **SCM: Git**, point it at your GitHub repo URL, branch
   `*/main`, script path `jenkins/Jenkinsfile`.
4. Under **Build Triggers**, tick **Poll SCM** with schedule
   `* * * * *` (polls every minute and picks up pushes — the
   practical equivalent of a webhook for a Jenkins instance that
   isn't publicly reachable).
5. **Manage Jenkins → Credentials** → add a "Username with password"
   credential with your Docker Hub username + password/access token,
   ID **exactly** `dockerhub-credentials`.
6. Edit `jenkins/Jenkinsfile` and replace `yourdockerhubusername`
   with your real Docker Hub username, commit, and push.
7. **Build Now** (or just push a commit — Poll SCM will pick it up
   within a minute).

The pipeline: installs deps + runs `pytest` → builds the Docker image
→ pushes it to Docker Hub → loads it into the kind cluster → applies
the K8s manifests and does `kubectl set image` (a real rolling
update, same mechanism as Task 1.a) → verifies the rollout.

**Submission checklist for 2.a:** `jenkins/Jenkinsfile`, a screenshot
of a green pipeline run (Stage View), and the console output showing
the image being pushed to Docker Hub and the rollout succeeding.

---

## Task 2.b — Prometheus, Alertmanager, Grafana

```bash
kubectl apply -f monitoring/prometheus/rbac.yaml
kubectl apply -f monitoring/prometheus/configmap.yaml
kubectl apply -f monitoring/prometheus/rules-configmap.yaml
kubectl apply -f monitoring/prometheus/deployment.yaml
kubectl apply -f monitoring/prometheus/service.yaml

kubectl apply -f monitoring/alertmanager/configmap.yaml
kubectl apply -f monitoring/alertmanager/deployment.yaml
kubectl apply -f monitoring/alertmanager/service.yaml

kubectl apply -f monitoring/grafana/datasource-configmap.yaml
kubectl apply -f monitoring/grafana/dashboard-provider-configmap.yaml
kubectl apply -f monitoring/grafana/dashboard-configmap.yaml
kubectl apply -f monitoring/grafana/deployment.yaml
kubectl apply -f monitoring/grafana/service.yaml
```

Access everything (open a separate terminal for each):

```bash
kubectl port-forward svc/prometheus-service 9090:9090 -n catsdogs
kubectl port-forward svc/alertmanager-service 9093:9093 -n catsdogs
kubectl port-forward svc/grafana-service 3000:3000 -n catsdogs
```

- Prometheus → `http://localhost:9090/targets` — confirm
  `kubernetes-pods` and `kubernetes-cadvisor` are both UP.
- Grafana → `http://localhost:3000` (admin/admin) — the "Cats vs
  Dogs - App Observability" dashboard is already there (provisioned
  automatically, no manual setup), showing CPU usage, memory
  consumption, request rate, classification failure rate, and pods
  up.

**Simulate a failure and trigger an alert (Task 2.b.4):**

```bash
kubectl port-forward svc/catsdogs-service 8080:80 -n catsdogs
```

In another terminal, push the classification failure rate up and
generate traffic:

```bash
kubectl set env deployment/catsdogs-app -n catsdogs CLASSIFY_FAILURE_RATE=0.9
curl http://localhost:8080/load/200
```

Wait ~1–2 minutes, then check:
- Prometheus → `http://localhost:9090/alerts` — `HighClassificationFailureRate`
  (and `AppInstanceDown` if you additionally scale the deployment to
  0 replicas) should move to **firing**.
- Alertmanager → `http://localhost:9093` — the firing alert appears
  there, routed to `default-receiver`.
- Grafana dashboard — the "Classification failure rate" and
  "Application request rate" panels should visibly spike.

Revert afterwards: `kubectl set env deployment/catsdogs-app -n catsdogs CLASSIFY_FAILURE_RATE=0.1`

**Submission checklist for 2.b:** `monitoring/prometheus/configmap.yaml`,
`monitoring/prometheus/rules-configmap.yaml` +
`monitoring/alertmanager/configmap.yaml`, a screenshot of the firing
alert in Prometheus/Alertmanager, a Grafana dashboard screenshot, and
a short written explanation (2–3 sentences) of what you observed —
e.g. "After raising CLASSIFY_FAILURE_RATE and generating load, the
error ratio crossed 30% within a minute, HighClassificationFailureRate
moved from OK to Firing, and Alertmanager received it and routed it
to the default receiver. The Grafana dashboard's failure-rate panel
and request-rate panel both reflected the injected load in real time."

---

## Task 3 — Notes API (Git, GitHub Actions, Docker Compose)

This is a separate, self-contained piece — see
**`task3-nodeapp/README.md`** for the full step-by-step (Git/GitHub
setup, feature-branch + PR workflow, the GitHub Actions workflow at
`.github/workflows/notes-api-ci.yml`, building/pushing the Docker
image, and running `docker compose up` with MongoDB).

---

## Validating all the YAML before you apply anything

```bash
python3 scripts/validate.py
```

Already run once during preparation — confirms every manifest
parses, Deployment selectors match their Pod template labels, Service
selectors match a Deployment, every referenced ConfigMap/Secret
exists, and all NodePorts (30200, 30230, 30290, 30293, plus the Helm
chart's 30210) are unique.

---

## Troubleshooting (same issues as the labs)

- **`permission denied ... docker.sock`** — Docker Desktop reset the
  socket permissions after a restart: `docker exec -u root jenkins
  chmod 666 /var/run/docker.sock`.
- **`No such container: desktop-control-plane`** — Kubernetes isn't
  currently enabled/running in Docker Desktop; re-enable it, wait for
  the 3 node containers to come up, then re-run the image-load step.
- **`flake8`/`pytest`: not found inside Jenkins** — pip-installed
  console scripts land in `/var/jenkins_home/.local/bin`, which isn't
  on the default pipeline `PATH`; the Jenkinsfile already does
  `export PATH=$PATH:/var/jenkins_home/.local/bin` at the top of the
  shell step.
- **NodePort not reachable at `localhost:<port>`** — kind doesn't
  expose NodePorts to the host directly; always use `kubectl
  port-forward` as shown above.

## CI/CD
The Jenkins pipeline (`jenkins/Jenkinsfile`) polls this repo, then runs: unit tests -> Docker build -> push to Docker Hub (alansojan10/catsdogs-app) -> rolling deploy to Kubernetes.

