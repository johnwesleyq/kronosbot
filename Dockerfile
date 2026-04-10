FROM python:3.10-slim

RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN git clone https://github.com/shiyu-coder/Kronos.git /app/Kronos-master

RUN pip install --no-cache-dir \
    torch transformers accelerate huggingface_hub pandas numpy \
    yfinance flask flask-cors requests

COPY . /app/

ENV KRONOS_PATH=/app/Kronos-master
ENV PYTHONPATH=/app:/app/Kronos-master

EXPOSE 5001

CMD ["python3", "server.py"]
