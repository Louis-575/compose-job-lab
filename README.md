# Usage
Run `docker compose up --build` to run.
This starts 3 containers, api, redis, and worker

To create a job, run
```bash
curl -X POST http://localhost:8000/jobs/demo
```
To view that job, run
```bash
curl http://localhost:8000/jobs/<job_id>
```

# Jobs
W.I.P
