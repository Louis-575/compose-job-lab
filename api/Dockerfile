FROM python:3.12-slim
WORKDIR /app
RUN pip install fastapi uvicorn redis pydantic python-multipart python-jose[cryptography] passlib[bcrypt]==1.7.4 bcrypt==4.0.1
COPY main.py .
CMD ["uvicorn", "main:app", "--host=0.0.0.0", "--port=8000"]
