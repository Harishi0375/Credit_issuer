FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Non-root user with the usual host UID, so files created in the project folder belong to you
RUN useradd -m -u 1000 agent

COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt && rm /tmp/requirements.txt

USER agent
WORKDIR /work
CMD ["bash"]