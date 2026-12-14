# Imagen del portal para Fly.io. Las bases NO van en la imagen: deploy/arranque.py las baja de la release de
# GitHub al volumen /data (una sola vez por versión, con verificación sha256).
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/matplotlib
WORKDIR /app

COPY deploy/requirements-portal.txt deploy/
RUN pip install --no-cache-dir -r deploy/requirements-portal.txt

COPY portal/ portal/
COPY deploy/arranque.py deploy/

EXPOSE 8080
CMD ["python", "deploy/arranque.py"]
