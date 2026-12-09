# Imagen del despliegue en Render (sirve igual en cualquier host con Docker).
# Etapa 1: Node genera los archivos del frontend que no se guardan en git (CSS de Tailwind, imágenes
# optimizadas y public/vendor). Etapa 2: Python sirve la API y esos archivos con un solo servidor FastAPI.

FROM node:22-slim AS frontend
WORKDIR /app
COPY . .
RUN npm ci && npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

# Las dependencias del servidor publicado son las del pyproject.toml de la raíz (las mismas que usa Vercel).
COPY pyproject.toml ./
RUN python -c "import tomllib; print('\\n'.join(tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))" > /tmp/requirements.txt \
    && pip install -r /tmp/requirements.txt

COPY backend ./backend
COPY schemas ./schemas
COPY data ./data
COPY --from=frontend /app/frontend/public ./frontend/public

# El servidor escribe sus trazas en backend/logs; corre sin permisos de administrador.
RUN mkdir -p backend/logs && useradd --create-home app && chown -R app backend/logs
USER app

WORKDIR /app/backend
# Render indica el puerto en PORT (10000 por defecto).
CMD ["sh", "-c", "exec uvicorn server.main:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers --forwarded-allow-ips='*'"]
