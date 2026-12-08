FROM python:3.12-slim
WORKDIR /app
COPY app.py schema.sql index.html ./
RUN useradd -m seatpulse && mkdir -p /app/data && chown -R seatpulse /app
USER seatpulse
ENV PORT=8000
EXPOSE 8000
CMD ["python","app.py"]
