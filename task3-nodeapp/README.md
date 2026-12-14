# Task 3 — Notes API (Git + GitHub Actions + Docker Compose)

A separate, standalone part of the submission from the Cats vs Dogs /
Kubernetes work above. This one is a basic Node.js + MongoDB app,
containerised and run with Docker Compose.

## Part A — Git + GitHub setup

```bash
cd ete-devops-exam
git init
git add .
git commit -m "Initial commit: ETE DevOps exam — Cats vs Dogs + Notes API"
git branch -M main
git remote add origin https://github.com/<your-username>/devops-ete-exam.git
git push -u origin main
```

## Part B — Feature branch → Pull Request (Task 3, bullet 2)

Make a genuine, reviewable change on its own branch, then merge it
through a PR instead of pushing straight to `main`:

```bash
git checkout -b feature/notes-count-endpoint
```

Add this to `task3-nodeapp/app/server.js`, just below the existing
`app.get("/notes", ...)` route:

```js
app.get("/notes/count", async (req, res) => {
  try {
    const count = await db.collection("notes").countDocuments();
    res.json({ count });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});
```

```bash
git add task3-nodeapp/app/server.js
git commit -m "Add GET /notes/count endpoint"
git push -u origin feature/notes-count-endpoint
```

Then on GitHub: **Pull requests → New pull request** → base `main` ←
compare `feature/notes-count-endpoint` → **Create pull request** →
**Merge pull request**. The push to the feature branch (and the
merge commit on `main`) both trigger the GitHub Actions workflow
below — take a screenshot of that run for the submission.

## Part C — GitHub Actions (Task 3, bullets 3–4)

`.github/workflows/notes-api-ci.yml` (at the repo root) runs on
every push/PR to `main`: it checks out the repo, installs the Node
dependencies, then runs a build check (`node --check server.js`) and
a test step. Take a screenshot of the green run under the repo's
**Actions** tab.

## Part D — Docker image → Docker Hub (Task 3, bullet 6)

```bash
cd task3-nodeapp
docker build -t notes-api:v1 .
docker tag notes-api:v1 <your-dockerhub-username>/notes-api:v1
docker login
docker push <your-dockerhub-username>/notes-api:v1
```

Submit the Docker Hub image link:
`https://hub.docker.com/r/<your-dockerhub-username>/notes-api`.

## Part E — Run with Docker Compose (Task 3, bullets 7–9)

```bash
cd task3-nodeapp
docker compose up -d --build
docker compose ps
```

This starts two containers on a custom bridge network (`notes-net`):
- `notes-api` — the Node app, published on `localhost:3000`
- `mongo` — MongoDB, with its data written to the named volume
  `mongo-data` so it survives `docker compose down` (persistent
  storage requirement)

Verify it works:

```bash
curl http://localhost:3000/health
curl -X POST http://localhost:3000/notes -H "Content-Type: application/json" -d "{\"text\":\"first note\"}"
curl http://localhost:3000/notes
curl http://localhost:3000/notes/count     # only works after the feature branch is merged
```

Take a screenshot of `docker compose ps` (both containers `Up`) and
of one of the `curl` responses for the submission.
