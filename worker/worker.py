# Importing libs
import time
import redis
import subprocess

# Creating objects
r = redis.Redis(host="redis", port=6379, decode_responses=True)

# Allowed commands which should be the only actions returned by the api.
ACTIONS = {
        "uname": ["uname", "-a"],
        "uptime": ["uptime"],
        "disk_df": ["df", "-h"],
}


# Appends logs file using hset() and hget()
def append_log(job_id: str, message: str) -> None:
    # Uses the job id as the key
    key = f"job:{job_id}"
    # Gets the existing logs file
    existing = r.hget(key, "logs") or ""
    # Adds back to the logs file
    r.hset(key, "logs", existing + message) 

# Runs forever loop, commonly used for background workers
while True:
    # Pops an item from the queue, returns None if no item, waits 5 seconds to start again
    item = r.brpop("job_queue", timeout=5)
    if not item:
        continue

    # The item is a tuple so this extracts the job id 
    job_id = item[1]
    # The job item is then made into a key
    key = f"job:{job_id}"

    # Read action
    action = r.hget(key, "action")

    # 
    
    # Logs a message of running job
    r.hset(f"job:{job_id}", "status", "running")
    append_log(job_id, "Job started\n")

    # This is where the worker does its work
    try:
        #Demo job as used in previous version
        if action is None:
            # Using fake work for learning purposes. In this case its a 5 second countdownfor
            for i in range(5):
                time.sleep(1)
                append_log(job_id, f"working... step {i+1}/5\n")
         
            # Logs a message of completed job
            r.hset(f"job:{job_id}", "status", "success")
            append_log(job_id, "Job completed successfully\n")
            continue

        # Gets the command from the action variable
        cmd = ACTIONS.get(action)

        # If the command is not recognised
        if cmd is None:
            r.hset(key, "status", "failed")
            append_log(job_id, f"Unknown action: {action}\n")
            continue

        # If the command is recognised
        append_log(job_id, f"Executing: {' '.join(cmd)}\n")
        # Runs the command using subprocess
        proc = subprocess.run(cmd, capture_output=True, text=True)
        r.hset(key, "exit_code", str(proc.returncode))
        
        if proc.stdout:
            append_log(job_id, f"\n--- stdout ---\n{proc.stdout}\n")
        if proc.stderr:
            append_log(job_id, f"\n--- stderr ---\n{proc.stderr}\n")
        if proc.returncode == 0:
            r.hset(key, "status", "success")
            append_log(job_id, "Job completed successfully\n")
        else:
            r.hset(key, "status", "failed")
            append_log(job_id, "Job failed (non-zero exit code)\n")
            

    except Exception as e:
        # Logs a message of failed job
        r.hset(f"job:{job_id}", "status", "failed")
        append_log(job_id, f"Job failed: {e}\n")


