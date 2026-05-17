#!/bin/sh
set -e

echo "[entrypoint] MySQL($MYSQL_HOST:$MYSQL_PORT) 준비될 때까지 대기..."
until nc -z "$MYSQL_HOST" "$MYSQL_PORT"; do
    sleep 1
done
echo "[entrypoint] MySQL 준비 완료."

echo "[entrypoint] makemigrations"
python manage.py makemigrations lottery --noinput

echo "[entrypoint] migrate"
python manage.py migrate --noinput

echo "[entrypoint] collectstatic"
python manage.py collectstatic --noinput

# 관리자 계정 자동 생성
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
    echo "[entrypoint] superuser 확인/생성"
    python manage.py shell <<EOF
from django.contrib.auth import get_user_model
User = get_user_model()
u = "$DJANGO_SUPERUSER_USERNAME"
if not User.objects.filter(username=u).exists():
    User.objects.create_superuser(
        username=u,
        password="$DJANGO_SUPERUSER_PASSWORD",
        email="${DJANGO_SUPERUSER_EMAIL:-admin@example.com}"
    )
    print(f"[entrypoint] superuser '{u}' 생성됨")
else:
    print(f"[entrypoint] superuser '{u}' 이미 존재")
EOF
fi

exec "$@"