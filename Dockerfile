# build phase
#get base image
FROM python:3.13.5-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

#working directory in container
WORKDIR /app

# install and update apt package manger, and curl and remove lists
RUN apt-get update && apt-get install -y \
    curl \
    --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# copy requriements.txt to /app dir in container
COPY requirements.txt .

# install requirements.txt in container
RUN  pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# copy project files into container dir
COPY . /app

# Exposes 8000 port for django
EXPOSE 8000

#ENTRYPOINT
ENTRYPOINT [ "python", "manage.py" ]

# CMD
CMD CMD [ "gunicorn","config.wsgi:application" , "-c", "gunicorn_config.py"]
