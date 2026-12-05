FROM node:24-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 APP_ENV=production FRONTEND_DIST=/srv/frontend
WORKDIR /srv/backend
COPY backend/requirements.txt backend/constraints.txt ./
RUN pip install --no-cache-dir pip==26.3 setuptools==84.2.1 \
    && pip install --no-cache-dir -r requirements.txt \
    && useradd --system --uid 10001 readx
COPY backend/ ./
COPY --from=frontend /build/frontend/dist /srv/frontend
USER readx
EXPOSE 8000
CMD ["python", "-m", "app.serve"]
