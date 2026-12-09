FROM python:3.11-slim
WORKDIR /pulse
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pulse ./pulse
COPY tests ./tests
COPY sample_data ./sample_data
CMD ["python", "-m", "pulse"]
