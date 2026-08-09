FROM python:3.13-slim

RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*


WORKDIR /data/app/
COPY . .

RUN pip install poetry

RUN poetry install --without dev

RUN poetry run python manage.py collectstatic --noinput
