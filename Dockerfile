FROM python:3.12-slim

# Install tectonic for LaTeX compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    tectonic \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir .

COPY . .

CMD ["python", "-m", "src.main"]
