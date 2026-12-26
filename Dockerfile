FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web .
RUN npm run build

FROM python:3.12-slim AS api
WORKDIR /app
# Carlito: the free font with Calibri's widths, for the resume PDFs
RUN apt-get update && apt-get install -y --no-install-recommends fonts-crosextra-carlito && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements.txt

COPY src ./src
COPY tests ./tests
COPY examples ./examples

ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TZ=UTC

ENTRYPOINT ["python", "-m", "outreach"]
CMD ["--help"]

FROM api
COPY --from=web /web/dist /app/web
