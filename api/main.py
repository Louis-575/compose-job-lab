# importing libs
import uuid
import redis
from fastapi import FastAPI

# creating objects for the api and redis
app = FastAPI()
r = redis.Redis(host="redis", port=6379, decode_responses=True)

# Endpoint: /jobs/demo
# Runs a function which creates a job and pushes it to the queue
@app.post("/jobs/demo")
def create_job():
    job_id = str(uuid.uuid4())

    r.hset(f"job{job_id}", mapping={
        "status": "queued",
        "logs": "Job created\n"
        })

    r.lpush("job_queue", job_id)

    return {"job_id": job_id}

# Endpoint: /jobs/{job_id}
# Runs a function which gets a jobs information
@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    data = r.hgetall(f"job:{job_id}")
    if not data:
        return {"error": "job not found"}
    return data
