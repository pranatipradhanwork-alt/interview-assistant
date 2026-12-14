# Interview Assistant in one container (Render, or any Docker host).
# Stage 1 builds the React page; stage 2 runs FastAPI, which serves that page and the API.

FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user PATH=/home/user/.local/bin:$PATH PYTHONUNBUFFERED=1 \
    FASTEMBED_CACHE_PATH=/home/user/fastembed \
    HOSTED=1 PORT=8000
WORKDIR /home/user/app

COPY --chown=user backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir --user -r backend/requirements.txt

COPY --chown=user . .
COPY --chown=user --from=web /web/dist frontend/dist

# Download the embedding model and build the FAISS index now, at build time,
# so the first visitor does not wait for a 130 MB download.
RUN mkdir -p data/uploads && python backend/ingest.py

EXPOSE 8000
# Secrets (GROQ_API_KEY, APP_PIN) come from the host's settings, never from this file.
CMD ["sh", "-c", "uvicorn main:app --app-dir backend --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
