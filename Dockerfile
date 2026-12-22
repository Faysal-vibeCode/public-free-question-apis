ARG PYTHON_TAG=3.15-slim
FROM python:${PYTHON_TAG}

WORKDIR /app

# Install DejaVu Unicode TTF fonts for cross-script ReportLab PDF export
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && adduser --disabled-password --gecos "" appuser \
    && mkdir -p /data && chown -R appuser:appuser /data

COPY pyproject.toml LICENSE README.md ./
COPY src/ ./src/

RUN pip install --no-cache-dir .

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "openquizforge.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
