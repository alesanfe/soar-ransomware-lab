FROM python:3.15-alpine@sha256:0f9552bb28711333da16915ec146f5e6bb44a7fdac9ced15dc17c2e0206346dd
RUN apk add --no-cache socat && pip install --no-cache-dir docker==7.1.0
COPY _constants.py /app/_constants.py
COPY _handler.py /app/_handler.py
COPY network_watcher.py /app/network_watcher.py
WORKDIR /app
ENV PYTHONPATH=/app
CMD ["python", "-u", "/app/network_watcher.py"]
