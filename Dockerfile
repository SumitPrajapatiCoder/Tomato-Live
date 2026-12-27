FROM python:3.11-slim
WORKDIR /srv/tomato
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pyproject.toml ./
COPY app ./app
COPY migrations ./migrations
RUN pip install --no-cache-dir .
RUN addgroup --system tomato && adduser --system --ingroup tomato tomato
USER tomato
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
