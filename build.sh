#!/usr/bin/env bash
# Render build script: install deps, collect static files, migrate DB
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
