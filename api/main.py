# importing libs
import uuid
import redis
from fastapi import FastAPI
from typing import Literal, Optional
from pydantic import BaseModel

# creating objects for the api and redis
app = FastAPI()
r = redis.Redis(host="redis", port=6379, decode_responses=True)

# Whitelist: These are the only allowed commands for security
AllowedAction = Literal["uname", "uptime", "disk_df", "check_service", "restart_service"]

# Inherits from BaseModel for inpit sanitation using the whitelist
class RunJobRequest(BaseModel):
    action: AllowedAction
    service: Optional[str] = None


# Endpoint: /jobs/demo
# Runs a function which creates a job and pushes it to the queue
# Does not take any arguments
@app.post("/jobs/demo")
def create_demo_job():
    # Creates an id for the job
    job_id = str(uuid.uuid4())
    # Sets the status and creates a log
    r.hset(f"job:{job_id}", mapping={
        "status": "queued", 
        "logs": "Job created\n"
    })
    # Adds the job to the job queue
    r.lpush("job_queue", job_id)
    # returns the job id to the command line
    return {"job_id": job_id}

# Endoint: /jobs/run
# Runs a function which creates a job which runs a command
# Takes an argument of a command request
@app.post("/jobs/run")
def create_run_job(req: RunJobRequest):
    # Creates an id for the job
    job_id = str(uuid.uuid4())
    # Sets the status, which gives the action and creates a log
    r.hset(f"job:{job_id}", mapping={
        "status": "queued", 
        "action": req.action,
        "service": req.service or "",
        "exit_code": "",
        "logs": f"Job created: action={req.action}, service={req.service}\n",
    })
    # Adds the job to the job queue
    r.lpush("job_queue", job_id)
    # returns the job id to the command line
    return {"job_id": job_id}
    

# Endpoint: /jobs/{job_id}
# Runs a function which gets a jobs information
@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    data = r.hgetall(f"job:{job_id}")
    if not data:
        return {"error": "job not found"}
    return data
