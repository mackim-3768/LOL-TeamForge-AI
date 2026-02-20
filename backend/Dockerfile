FROM python:3.11-slim

WORKDIR /app

# Runtime binaries needed for YouTube audio fallback transcription
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy backend source code
COPY backend/ ./backend/
COPY Context/ ./Context/

ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "backend.core_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
