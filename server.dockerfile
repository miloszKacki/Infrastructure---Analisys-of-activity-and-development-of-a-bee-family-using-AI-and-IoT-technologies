FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/

RUN pip install --no-cache-dir -r requirements.txt

COPY ServerApplication/ /app/ServerApplication/

WORKDIR /app/ServerApplication

ENV PYTHONPATH="/app"

CMD ["python", "Server.py"]