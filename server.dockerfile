FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/

COPY ServerApplication/ /app/ServerApplication/

RUN pip install --no-cache-dir -r requirements.txt

WORKDIR /app/ServerApplication

ENV PYTHONPATH="/app"

CMD ["python", "Server.py"]