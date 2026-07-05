FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/

RUN pip install --no-cache-dir -r requirements.txt

COPY ServerApplication/ /app/ServerApplication/

WORKDIR /app/ServerApplication

ENV PYTHONPATH="/app"
ENV LABEL_OUTSIDE_LINK="https://kask.eti.pg.edu.pl/pi-see-bee-server/"

CMD python Server.py > ./logs/ServerOutput.txt