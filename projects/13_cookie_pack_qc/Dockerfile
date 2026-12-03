# Pack Count QC: FastAPI + ONNX Runtime on the CPU. No PyTorch, no GPU needed.
ARG BASE=python:3.12-slim
FROM ${BASE}

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    QC_DATA_DIR=/data \
    TZ=Asia/Jakarta

RUN apt-get update \
 && apt-get install -y --no-install-recommends libgomp1 libglib2.0-0 tzdata \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
# behind a TLS-inspecting proxy: docker build --secret id=pipca,src=/path/ca.crt ...  (not kept in the image)
RUN --mount=type=secret,id=pipca,required=false \
    if [ -s /run/secrets/pipca ]; then export PIP_CERT=/run/secrets/pipca; fi; \
    pip install -r requirements.txt

COPY app ./app
COPY models ./models
COPY tools ./tools

# a non-root user; "video" so a USB camera passed with --device can be opened
RUN useradd -r -u 10001 -G video -d /srv qc \
 && mkdir -p /data && chown -R qc /data /srv
USER qc
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=20s --timeout=4s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3)" || exit 1

# one worker: the camera and the analysis live in this process
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers"]
