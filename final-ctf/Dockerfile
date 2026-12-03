FROM python:3.12-slim
WORKDIR /app
# Standard-library server: no apt, pip, API key or model download.
RUN useradd --create-home --uid 10001 campus
COPY --chown=campus:campus web ./web
USER campus
ENV BIND_HOST=0.0.0.0 PORT=5000 PYTHONUNBUFFERED=1
EXPOSE 5000 8101 8103 8105
CMD ["python", "web/app.py"]
