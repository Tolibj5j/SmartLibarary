#!/bin/sh
# Render (va boshqa PaaS) uchun ishga tushirish: baza migratsiyasi, bootstrap, gunicorn.
set -e
echo "==> Migratsiya"
python manage.py migrate --noinput
echo "==> Bootstrap (super-admin, demo, Telegram webhook)"
python manage.py bootstrap
echo "==> Gunicorn ${PORT:-8000}-portda"
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers "${WEB_CONCURRENCY:-2}" --timeout 120 --access-logfile -
