FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY asistencia/ asistencia/
EXPOSE 8001
CMD ["python", "-m", "asistencia", "--host", "0.0.0.0"]
