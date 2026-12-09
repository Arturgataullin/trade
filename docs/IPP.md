# ИПП: инструкция по подготовке и применению

- **Проект:** Exchange Simulator
- **Автор:** Arturgataullin
- **Репозиторий:** [github.com/Arturgataullin/trade](https://github.com/Arturgataullin/trade)
- **Демонстрационный адрес:** [exchange-sim.psp.dozen.mephi.ru](https://exchange-sim.psp.dozen.mephi.ru)
- **Редакция документа:** 10.12.2026

## Назначение

В Exchange Simulator пользователь настраивает эксперимент с торговыми инструментами и стратегиями, запускает его и просматривает заявки, сделки, балансы и результат.

## Подготовка сервера

Для запуска нужны Docker Engine с Compose и домен, указывающий на сервер. Входящие порты 80 и 443 должны быть открыты. При первом запуске Caddy получает сертификат HTTPS.

На сервере клонируйте репозиторий и создайте файл настроек:

```bash
git clone https://github.com/Arturgataullin/trade.git
cd trade
cp .env.deploy.example .env.deploy
```

Заполните в `.env.deploy` переменные `APP_DOMAIN`, `POSTGRES_PASSWORD`, `DATABASE_URL_DOCKER`, `JWT_SECRET` и `PASSWORD_PEPPER`. Для демонстрационного сервера значение `APP_DOMAIN` равно `exchange-sim.psp.dozen.mephi.ru`. В строке `DATABASE_URL_DOCKER` используйте адрес `db:5432` и тот же пароль, что в `POSTGRES_PASSWORD`. Специальные символы пароля в URL нужно закодировать. Не оставляйте примерные секреты и не добавляйте `.env.deploy` в Git.

На демонстрационном сервере команды Docker выполняются через `sudo`:

```bash
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml up -d --build
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml ps -a
```

Compose запускает PostgreSQL и применяет миграции. После этого стартуют API, два обработчика экспериментов и Caddy с сайтом. Контейнер `migrate` должен завершиться с кодом `0`. Проверьте `https://<APP_DOMAIN>/health`: ответом будет `{"status":"ok"}`. База данных и сертификаты Caddy хранятся в томах Docker.

Для обновления выполните `git pull --ff-only origin main` и снова запустите `sudo docker compose --env-file .env.deploy -f compose.deploy.yaml up -d --build`. Compose применит миграции перед запуском новых контейнеров API и обработчиков. Перед обновлением сделайте резервную копию БД.

## Демонстрационные данные

Эта команда добавляет BTC, ETH, USD, пары BTC/USD и ETH/USD, демо пользователя и сохранённый эксперимент. Укажите логин и пароль для демо пользователя:

```bash
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml exec -e DEMO_EMAIL=demo@example.org -e DEMO_PASSWORD=replace_with_demo_password api python -m backend.scripts.seed_demo
```

При повторном запуске пользователь и эксперимент «Демо: BTC/USD и ETH/USD» не дублируются. Пароль пользователя и число тактов уже созданного эксперимента остаются прежними. Демо пользователь не получает права администратора.

Чтобы назначить первого администратора, сначала зарегистрируйте отдельного пользователя на сайте, затем выполните:

```bash
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml exec api python -m backend.scripts.promote_admin user@example.org
```

Вместо `user@example.org` укажите email этого пользователя.

## Работа пользователя

1. Зарегистрируйтесь на сайте или войдите в существующую учётную запись.
2. В разделе «Эксперименты» создайте конфигурацию или откройте демо эксперимент. Укажите инструменты, число тактов, seed, балансы, объёмы и стратегии.
3. Сохраните конфигурацию и нажмите «Запустить». Такты выполняются в фоновых обработчиках.
4. На экране мониторинга нажимайте «Обновить», чтобы увидеть прогресс, стакан, сделки и результат. Обновление страницы не удаляет запуск.
5. Дождитесь статуса «Завершён» либо остановите активный запуск кнопкой «Остановить».

Администратор управляет ролями пользователей, активами и торговыми инструментами. Обычный пользователь видит только свои эксперименты и запуски.

## Диагностика

```bash
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml logs --tail=100 api worker web migrate
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml ps -a
```

Если миграции завершились с ошибкой, проверьте строку подключения и состояние `db`. Если сайт работает, но такты не идут, смотрите журнал `worker`. Для остановки приложения используйте `sudo docker compose --env-file .env.deploy -f compose.deploy.yaml down`: тома останутся на месте. Команда `down -v` удалит тома вместе с данными.

## Локальная разработка

Локальный запуск без контейнеров приложения описан в [README](../README.md).
