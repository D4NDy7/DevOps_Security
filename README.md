# DevOps Security: Построй, Сломай, Защити

Лабораторная работа по безопасности DevOps-инфраструктуры.  
Курс «DevOps: от принципов к практике» — Магистратура — МГТУ им. Н.Э. Баумана

> **Важно:** все действия выполняются только на локальной машине в изолированной Docker-среде.

---

## Требования

- Docker и Docker Compose v2.x+
- Git
- `curl` для HTTP-запросов
- `psql` (опционально, для Task 1 атаки C)

---

## Структура проекта

```
├── task1/              Утечка секретов из Docker-образа
│   ├── vulnerable-app/ фаза ПОСТРОЙ — уязвимая версия
│   └── secure-app/     фаза ЗАЩИТИ — исправленная версия
│
├── task2/              Побег из контейнера через privileged-режим
│   ├── escape-lab/     фаза ПОСТРОЙ — уязвимая версия
│   └── secure-escape/  фаза ЗАЩИТИ — исправленная версия
│
├── task3/              Эксплуатация незащищённой сети
│   ├── network-lab/    фаза ПОСТРОЙ — уязвимая версия
│   └── secure-network/ фаза ЗАЩИТИ — исправленная версия
│
└── bonus/              Бонус: unpinned-теги + root + отсутствие лимитов
    ├── vulnerable/
    └── secure/
```

---

## Задача 1 — Утечка секретов из Docker-образа

**Уязвимости:** секреты в `ENV`-инструкциях Dockerfile, секреты в `docker-compose.yml`, открытый порт БД, `/debug`-эндпоинт.

### Фаза 1: ПОСТРОЙ

```bash
cd task1/vulnerable-app
docker compose up -d --build
# Проверить: http://localhost:5000
```

### Фаза 2: СЛОМАЙ

```bash
# Атака A — секреты в слоях образа
docker history vulnerable-app-web-1 --no-trunc

# Атака B — дамп переменных окружения
docker inspect vulnerable-app-web-1 --format='{{json .Config.Env}}' | python3 -m json.tool
docker exec vulnerable-app-web-1 env
curl http://localhost:5000/debug | python3 -m json.tool

# Атака C — прямое подключение к БД (порт открыт наружу)
docker exec -it vulnerable-app-db-1 psql -U root -d production
```

### Фаза 3: ЗАЩИТИ

```bash
docker compose down
cd ../secure-app
docker compose up -d --build

# Проверка — секретов нет в слоях
docker history secure-app-web-1 --no-trunc
# Проверка — секретов нет в env
docker inspect secure-app-web-1 --format='{{json .Config.Env}}'
# Проверка — /debug возвращает 404
curl http://localhost:5000/debug
# Проверка — порт 5432 недоступен с хоста
```

---

## Задача 2 — Побег из контейнера через privileged-режим

**Уязвимости:** `privileged: true`, `pid: host`, монтирование `/:/host`, монтирование Docker socket.

### Фаза 1: ПОСТРОЙ

```bash
cd task2/escape-lab
docker compose up -d
```

### Фаза 2: СЛОМАЙ

```bash
docker exec -it escape-lab-monitor-1 sh

# Атака A — чтение файлов хоста
cat /host/etc/shadow
ls /host/home/*/.ssh/

# Атака B — процессы хоста
ps aux

# Атака C — полный побег через chroot
chroot /host /bin/bash
whoami    # root
hostname  # имя хоста
docker ps # все контейнеры хоста
exit
```

### Фаза 3: ЗАЩИТИ

```bash
docker compose down
cd ../secure-escape
docker compose up -d

docker exec -it secure-escape-monitor-1 sh
# Проверка — /host не существует
ls /host
# Проверка — только процессы контейнера
ps aux
# Проверка — файловая система read-only
touch /test.txt
```

---

## Задача 3 — Эксплуатация незащищённой сети

**Уязвимости:** все контейнеры в одной сети, Redis без пароля, пароль БД в `docker-compose.yml`.

### Фаза 1: ПОСТРОЙ

```bash
cd task3/network-lab
docker compose up -d

# Записать токен в Redis
docker exec -it network-lab-api-1 sh -c 'curl http://localhost:8000/api/secret'
```

### Фаза 2: СЛОМАЙ

```bash
docker exec -it network-lab-frontend-1 sh

# Атака A — разведка сети
nmap -sn 172.18.0.0/24
nmap -p 1-10000 redis db api

# Атака B — кража данных из Redis
redis-cli -h redis
KEYS *
GET admin_token
SET admin_token 'hacked-token-12345'

# Атака C — подключение к PostgreSQL
apk add --no-cache postgresql-client
PGPASSWORD=admin123 psql -h db -U admin -d users
```

### Фаза 3: ЗАЩИТИ

```bash
docker compose down
cd ../secure-network
docker compose up -d

# Проверка — frontend не видит redis и db
docker exec -it secure-network-frontend-1 sh -c 'ping -c1 redis'
docker exec -it secure-network-frontend-1 sh -c 'ping -c1 db'
# Проверка — api доступен из frontend
docker exec -it secure-network-frontend-1 sh -c 'curl http://api:8000/api/users'
# Проверка — Redis защищён паролем
docker exec -it secure-network-api-1 sh -c 'redis-cli -h redis -a StrongRedisPass! PING'
```

---

## Бонус — Unpinned-теги, root-пользователь, отсутствие лимитов

**Уязвимость:** `alpine:latest` и `python:latest` — теги не фиксируют конкретный образ, что создаёт риск supply-chain атаки. Контейнеры работают от root (uid=0). Нет ограничений CPU/memory — возможен DoS.

```bash
# Демонстрация: контейнер работает как root
cd bonus/vulnerable
docker compose up -d
docker exec -it vulnerable-worker-1 whoami   # root

# Исправление: pinned-версии + nobody + лимиты + healthcheck
docker compose down
cd ../secure
docker compose up -d
docker exec -it secure-worker-1 whoami   # nobody
```

---

## Таблица уязвимостей

| Уязвимость | Вектор атаки | Потенциальный ущерб | Метод защиты |
|---|---|---|---|
| Хардкод секретов | `docker history`, `docker inspect`, `/debug` | Компрометация БД, облака, JWT-подделка | `.env` + Docker Secrets + `.gitignore` |
| Privileged-контейнер | `chroot /host`, чтение `/host/etc/shadow` | Полный контроль над хостом | `cap_drop: ALL`, `read_only`, без монтирования хоста |
| Flat network | `nmap`, `redis-cli`, `psql` из frontend | Кража токенов, запись в БД | Изолированные сети, `internal: true`, пароль Redis |
| Unpinned-теги + root | Supply chain, эскалация привилегий | Замена образа, root-доступ внутри контейнера | Pinned-версии, `user: nobody`, ресурсные лимиты |
