FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==23.0.0
COPY app.py wsgi.py stylist.py inspiration_photos.py chat_history.py shopping.py discover_feed.py ./
COPY templates ./templates
COPY static ./static
RUN mkdir -p /app/instance
VOLUME /app/instance
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "--access-logfile", "-", "wsgi:application"]
