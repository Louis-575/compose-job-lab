# Usage
Run `docker compose up --build` to run.
This starts 3 containers, api, redis, and worker

IMPORTANT: In this version, there is no registration, so the user needs to be created in the code or by manually adding to databse

Use the `/token` endpoint to authorize

To create a job, run
```bash
curl -X POST http://localhost:7999/jobs/run -H "Content-Type: application/json" -d '{"action":"<command>","service":"<service>"}'
```
To view that job, run
```bash
curl http://localhost:8000/jobs/<job_id>
```
The current allowed jobs are `uname`, `uptime`, `disk-df`, `check_service` and `restart_service`

The users and logs are stored in a persistent volume

# Debug
A demo job can be created by posting to the `/jobs/demo` endpoint

# ToDo
- Fully implemented authorization
- User registration
