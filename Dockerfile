FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/autoclip

RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg \
      fonts-dejavu-core \
      libgomp1 \
      ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system autoclip \
    && useradd --system --gid autoclip --create-home autoclip

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY app ./app
COPY engine ./engine

RUN mkdir -p /data /app/temp /home/autoclip/.cache/huggingface \
    && chown -R autoclip:autoclip /app /data /home/autoclip

USER autoclip

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
