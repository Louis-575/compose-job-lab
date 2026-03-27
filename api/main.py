# importing libs
import uuid
import redis
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from typing import Literal, Optional
from pydantic import BaseModel
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext

# creating objects for the api and redis
app = FastAPI()
r = redis.Redis(host="redis", port=6379, decode_responses=True)

# Whitelist: These are the only allowed commands for security
AllowedAction = Literal["uname", "uptime", "disk_df", "check_service", "restart_service"]

# Inherits from BaseModel for input sanitation using the whitelist
class RunJobRequest(BaseModel):
    action: AllowedAction
    service: Optional[str] = None

# Authentication

# Global variables
SECRET_KEY = "93aedcd343f36f75d8837d4c628c0cf300d208cbfad4f48eeec37c193dda8720"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


# Temporary database, for the purposes of this authentication test
temp_db = {
    "lou": {
        "username": "lou",
        "hashed_password": "$2b$12$Ax39y9E2FtYFTGCwezXJg.wuY85Jv40fu4UH4BDJMcgQ3hM3MC.zq",
        "email": "lou@lou.com",
        "disabled": False,
    }
}

# User database

def create_user(user: dict):
    key = f"user:{user['username']}"

    r.hset(key, mapping ={
        "username": user["username"],
        "email": user["email"],
        "hashed_password": user["hashed_password"],
        "disabled": str(user.get("disabled", False)),
        })

def get_user(username: str | None = None):
    user_data = r.hgetall(f"user:{username}")

    if not user_data:
        return None

    user_data["disabled"] = user_data["disabled"] == "True" # Needed as redis only stores strings, so this converts to a boolean value
    return userInDB(**user_data)

# TEMPORARY: Creating user
#create_user(temp_db["lou"])

# Using BaseModel to define these objects
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: str | None = None

class User(BaseModel):
    username: str
    email: str | None = None
    disabled: bool | None = None 

class userInDB(User):
    hashed_password: str

# Password hashing initialization
password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Password verification function
def verify_password(plain_password, hashed_password):
    return password_context.verify(plain_password, hashed_password)

# Function to generate password hashed_password
def get_password_hash(password):
    return password_context.hash(password)

# Function to get the user from the database, returns using the userInDB model
# DEPRECATED
#def get_user(db, username: str | None):
#    if username in db:
#        user_data = db[username]
#        return userInDB(**user_data)

# Function which returns the user if the password is correct, or returns false if the yser doesn't exist or the password is not verified
def authenticate_user(username: str, password: str):
    user = get_user(username)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

# Function to create the users jwt token, takes an exipry time or sets a default expiry time
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes = 15)

    to_encode.update({"exp": expire}) # Adds the expiry time to the user dictionary
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# Function accepts a token, where Depends() parses the token data. It returns the current user that is trying to get access
async def get_current_user(token: str = Depends(oauth2_scheme)): 
    # Exception which is thrown if the user is not authorized
    credential_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials", headers={"WWW-Authenticate": "Bearer"})
    try:
        # Decodes the token using the decoding algorithm
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        if username is None:
            raise credential_exception

        token_data = TokenData(username=username)
        
    except JWTError:
        raise credential_exception

    user = get_user(username=token_data.username)
    if user is None:
        raise credential_exception

    return user

# Checks if a user is disabled or not
async def get_current_active_user(current_user: userInDB = Depends(get_current_user)):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="inactive_user")

    return current_user

# Endpoint: /token
# Returns a jwt token for the correct user
@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()): # Accepts a username and password form
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password", headers={"WWW-Authenticate": "Bearer"})
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.username}, expires_delta= access_token_expires)
    return {"access_token": access_token, "token_type": "bearer"}

# Endpoint: /users/me
# Returns a user, this is an endpoint which requires authorization, because of Depends(get_current_active_user)
@app.get("/users/me/", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    return current_user


# Endpoint: /users/me
# Returns a user, this is an endpoint which requires authorization
@app.get("/users/me/items")
async def read_own_items(current_user: User = Depends(get_current_active_user)):
    return [{"item_id": 1, "owner": current_user}]


# Endpoint: /jobs/demo
# Runs a function which creates a job and pushes it to the queue
# Does not take any arguments
@app.post("/jobs/demo")
def create_demo_job(current_user: User = Depends(get_current_active_user)):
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
def create_run_job(req: RunJobRequest): # The query parameter passed to the api must be in the form of a json because BaseModel is used as the query parameter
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

# Test endpoint
@app.get("/test/{item_id}")
async def test(item_id: str, query: int = 1):
    return { "item": item_id, "query": query }



# TEMPORARY!!! Gets a password hash to use to test the api
password_hash_TEMP = get_password_hash("lou1234")
print(password_hash_TEMP, flush=True)
