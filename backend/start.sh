#!/bin/sh
# Render (va boshqa PaaS) uchun ishga tushirish: baza migratsiyasi, bootstrap, gunicorn.
set -e
echo "==> Collect static files"
python manage.py collectstatic --noinput --clear
echo "==> Migratsiya"
python manage.py migrate --noinput
echo "==> Bootstrap (super-admin, demo, Telegram webhook)"
python manage.py bootstrap
if [ "$SEED_LARGE" = "1" ]; then
  # Katta demo ma'lumotlar fonda yoziladi, sayt shu paytda ham ochiladi.
  # Bor muassasalar o'tkazib yuboriladi, shuning uchun har ishga tushishda xavfsiz.
  echo "==> Katta demo ma'lumotlar (fonda)"
  python manage.py seed_large &
fi
echo "==> Gunicorn ${PORT:-8000}-portda"
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers "${WEB_CONCURRENCY:-2}" --timeout 120 --access-logfile -
