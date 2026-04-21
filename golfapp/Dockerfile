FROM python:3.12-slim

WORKDIR /app

# Dependencias del sistema para SQLite
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsqlite3-dev \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Directorio para la base de datos (se monta como volumen en Fly.io)
RUN mkdir -p /data

# Variable de entorno para la ruta de la DB
ENV DB_PATH=/data/golfapp.db

EXPOSE 8080

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8080"]
