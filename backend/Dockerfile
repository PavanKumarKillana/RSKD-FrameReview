FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend /app/backend
COPY database /app/database
COPY samples /app/samples
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]

