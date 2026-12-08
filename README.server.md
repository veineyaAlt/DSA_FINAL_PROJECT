# Secret Santa — сервис тайных подарков

Семестровый проект по курсу **Database Systems (Fall 2026)**.
Стек: **Python 3.14 / Flask 3 + SQLite 3** (весь код — Python, ШАБЛОНЫ — Jinja2).

## Структура

```
SecretSanta/
├── proposal_secret_santa.docx     ← proposal для печати (обложка + секции 1–11, 4 стр.)
├── proposal/
│   ├── erd.png                    ← ERD (используется в docx)
│   ├── erd.py                     ← генератор ERD
│   └── build_docx.py              ← генератор proposal (заполни ИМЯ/ID/преподавателя!)
├── app/
│   ├── app.py                     ← Flask: routes, auth, жеребьёвка с исключениями
│   ├── db.py                      ← подключение/инициализация
│   ├── schema.sql                 ← DDL: 7 таблиц, констрейнты, индексы, VIEW
│   ├── seed.py                    ← демо-данные: 7 пользователей, 2 группы
│   ├── templates/ + static/       ← UI (Bootstrap 5 CDN)
├── tests/test_db.py               ← 15 тест-кейсов (констрейнты + JOIN-запросы)
└── README.md
```

## Локальный запуск

```bash
cd app
python3 seed.py          # создаёт santa.db с демо-данными
python3 app.py           # http://0.0.0.0:8000
```

Логины из seed (пароль у всех `demo1234`):
`alisher@ex.com`, `dilnoza@ex.com`, `nikita@ex.com`, `sabina@ex.com`,
`temur@ex.com`, `lola@ex.com`, `aziz@ex.com`.

## Тесты

```bash
python3 tests/test_db.py
# Result: passed 15, failed 0
```

## Стек, выбранный для proposal

| Слой      | Технология                      |
|-----------|---------------------------------|
| Front-end | Jinja2 + Bootstrap 5.3 (CDN)    |
| Back-end  | Python 3.14 + Flask 3.1         |
| DB        | SQLite 3.45+ (WAL, FK, CHECK)   |

## Деплой на свой VPS (Ubuntu)

Готовые артефакты в каталоге `deploy/`:

| Файл            | Куда положить                                |
|-----------------|----------------------------------------------|
| `santa.service` | `/etc/systemd/system/santa.service`          |
| `nginx.conf`    | `/etc/nginx/sites-available/santa` (+ symlink в `sites-enabled`) |
| `backup.sh`     | `/srv/santa/deploy/backup.sh` (права `chmod +x`, добавить в cron) |

Пошагово:

```bash
# 1. Каталоги и код
sudo mkdir -p /srv/santa/data /srv/backup /var/log/santa
sudo chown www-data:www-data /srv/santa/data /var/log/santa
sudo cp -r <project>/app /srv/santa/app

# 2. venv и зависимости
cd /srv/santa/app && sudo -u www-data python3 -m venv .venv
sudo -u www-data .venv/bin/pip install flask gunicorn

# 3. Секретный ключ (один раз) и юнит systemd
KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
sudo sed -e "s|CHANGE_ME_PASSWORD_TOKEN|$KEY|" deploy/santa.service \
         > /etc/systemd/system/santa.service
sudo systemctl daemon-reload && sudo systemctl enable --now santa

# 4. nginx + ваш сертификат
sudo cp deploy/nginx.conf /etc/nginx/sites-available/santa
sudo sed -e "s|santa.example.com|<ваш-домен>|" -i /etc/nginx/sites-available/santa
sudo ln -sf /etc/nginx/sites-available/santa /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
# сертификаты уже есть → пропишите пути в ssl_certificate / ssl_certificate_key
# (альтернатива: certbot --nginx -d <ваш-домен>)

# 5. Файрвол — только 22/80/443
sudo ufw allow 22,80,443/tcp && sudo ufw enable

# 6. Бэкап по расписанию (ежедневно 04:00, хранение 14 дней)
sudo cp deploy/backup.sh /srv/santa/deploy/ && sudo chmod +x /srv/santa/deploy/backup.sh
sudo mkdir -p /srv/santa/deploy
( echo "0 4 * * * root /srv/santa/deploy/backup.sh" \
  > /etc/cron.d/santa-backup )
```

Проверка: `curl -fs http://127.0.0.1:8000/health` → `ok`;
снаружи: `curl -fsIS https://<ваш-домен>/health` → `HTTP/2 200`.

SQLite-файл БД наружу никогда не публикуется — обращение только через приложение;
`PRAGMA foreign_keys=ON` включается на каждом соединении.

## Возможные расширения (planned extensions)

- напоминания о дедлайне по e-mail;
- экспорт вишлиста в PDF;
- анонимный чат «Санта → получатель»;
- статистика обменов по годам (агрегатный отчёт).
