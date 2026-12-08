FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py database.py schema.sql schema.postgres.sql index.html ./
COPY vendor/ ./vendor/
RUN useradd -m seatpulse && mkdir -p /app/data && chown seatpulse /app/data
USER seatpulse
ENV PORT=8000 DB_PATH=/app/data/seatpulse.db
EXPOSE 8000
CMD ["python","app.py"]
