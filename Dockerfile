# LESSON 17 - Container image for the backend
# Purpose: Recipe to package the API into a Docker image.
# Build + run it together with the database:  docker compose up -d --build

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/models \
    TOKENIZERS_PARALLELISM=false

# A normal user to run the app. Never run a server as root.
RUN useradd --create-home appuser
WORKDIR /app

# 1. PyTorch, CPU-only. The normal Linux build also downloads ~3 GB of NVIDIA GPU libraries we don't use.
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

# 2. Python libraries. requirements.txt is copied BEFORE the code, so this slow step is
#    cached and skipped on rebuilds where only the code changed.
COPY requirements.txt .
RUN pip install -r requirements.txt

# From here on, everything runs as appuser.
RUN chown appuser /app
USER appuser

# 3. Download the two AI models INTO the image, then forbid downloads at runtime.
RUN python -c "from sentence_transformers import SentenceTransformer, CrossEncoder; \
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); \
CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')"
ENV HF_HUB_OFFLINE=1

# 4. The code and policy documents, then build the search index from the documents.
COPY --chown=appuser . .
RUN python -m app.rag.ingest --force

EXPOSE 8000
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]