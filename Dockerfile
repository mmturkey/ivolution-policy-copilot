FROM python:3.13-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    DO_NOT_TRACK=1

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends libgl1 libglib2.0-0t64 && \
    rm -rf /var/lib/apt/lists/*

RUN addgroup --system rag && adduser --system --ingroup rag --home /home/rag rag && \
    mkdir -p /home/rag/.cache && \
    chown rag:rag /home/rag/.cache

COPY requirements.txt ./
# Docling 2.130 requires PP_OCRV6_LANGS, which RapidOCR 3.10.0 removed.
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install \
        --index-url https://pypi.org/simple \
        --extra-index-url https://download.pytorch.org/whl/cpu \
        torch==2.14.1+cpu torchvision==0.29.1+cpu && \
    python -m pip install -r requirements.txt rapidocr==3.9.2 && \
    python -m pip check

COPY --chown=rag:rag app ./app

USER rag

EXPOSE 8000

CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
