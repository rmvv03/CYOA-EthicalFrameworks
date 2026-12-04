FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TERM=xterm-256color

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY game/ ./game/
COPY data/ ./data/

# Run as a non-root user
RUN useradd --create-home player
USER player

ENTRYPOINT ["python", "-m", "game"]
