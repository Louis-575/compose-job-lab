# Importing libs
import time
import redis

# Creating objects
r = redis.Redis(host="redis", port=6379, decode_responses=True)

# Appends logs file using hset() and hget()
def log(job_id, message):
    r.hset(f"job:{job_id}", "logs", 
           r.hget(f"job:{job_id}", "logs") + message)

# Runs forever loop, commonly used for background workers
while True:
    # Pops an item from the queue, returns None if no item, waits 5 seconds to start again
    job_id = r.brpop("job_queue", timeout=5)
    if not job_id:
        continue

    # The item is a tuple so this extracts the string
    job_id=job_id[1]

    # Logs a message of running job
    r.hset(f"job:{job_id}", "status", "running")
    log(job_id, "Job started\n")

    # This is where the worker does its work
    try:
        # Using fake work for learning purposes. In this case its a 5 second countdown
        for i in range(5):
            time.sleep(1)
            log(job_id, f"working... step {i+1}/5\n")

        # Logs a message of completed job
        r.hset(f"job:{job_id}", "status", "success")
        log(job_id, "Job completed successfully\n")
    except Exception as e:
        # Logs a message of failed job
        r.hset(f"job:{job_id}", "status", "failed")
        log(job_id, f"Job failed: {e}\n")
