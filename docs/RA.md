# РА: руководство администратора

- **Проект:** Exchange Simulator
- **Автор:** Arturgataullin
- **Репозиторий:** [github.com/Arturgataullin/trade](https://github.com/Arturgataullin/trade)
- **Адрес сайта:** [exchange-sim.psp.dozen.mephi.ru](https://exchange-sim.psp.dozen.mephi.ru)
- **Редакция документа:** 10.12.2026

## Подготовка сервера

Для запуска нужны Docker Engine с Compose и домен, указывающий на сервер. Откройте входящие порты 80 и 443. Caddy получает сертификат HTTPS при первом запуске.

Клонируйте репозиторий и создайте файл настроек:

```bash
git clone https://github.com/Arturgataullin/trade.git
cd trade
cp .env.deploy.example .env.deploy
```

Заполните в `.env.deploy` переменные `APP_DOMAIN`, `POSTGRES_PASSWORD`, `DATABASE_URL_DOCKER`, `JWT_SECRET` и `PASSWORD_PEPPER`. Для демонстрационного сервера значение `APP_DOMAIN` равно `exchange-sim.psp.dozen.mephi.ru`. В `DATABASE_URL_DOCKER` используйте адрес `db:5432` и тот же пароль, что в `POSTGRES_PASSWORD`. Если пароль содержит специальные символы, закодируйте их в URL. Не храните `.env.deploy` в Git.

На демонстрационном сервере Docker запускается через `sudo`:

```bash
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml up -d --build
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml ps -a
```

Compose запускает PostgreSQL, применяет миграции, затем поднимает API, два обработчика экспериментов и Caddy. Для `migrate` нормален статус `Exited (0)`. Проверьте `https://<APP_DOMAIN>/health`: ожидается `{"status":"ok"}`. База данных и сертификаты Caddy хранятся в томах Docker.

## Первый администратор и справочник рынка

На сайте зарегистрируйте отдельную учётную запись администратора. По умолчанию новый пользователь получает роль `user`. Чтобы выдать ему роль `admin`, выполните:

```bash
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml exec api python -m backend.scripts.promote_admin user@example.org
```

Замените `user@example.org` на email зарегистрированного пользователя. После обновления страницы откройте раздел «Администрирование». В таблице «Пользователи и роли» можно менять роли других пользователей. В разделе «Виртуальные активы» добавьте символ и название актива. В разделе «Торговые инструменты» выберите базовый и котируемый активы. Нажатие на созданный актив или инструмент включает либо отключает его. Обычный пользователь не может открывать административные разделы.

Для демонстрации можно добавить BTC, ETH, USD, пары BTC/USD и ETH/USD, обычного пользователя и готовый эксперимент:

```bash
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml exec -e DEMO_EMAIL=demo@example.org -e DEMO_PASSWORD=replace_with_demo_password api python -m backend.scripts.seed_demo
```

При повторном запуске скрипт не создаёт второго пользователя и второй эксперимент с названием «Демо: BTC/USD и ETH/USD». Пароль существующего пользователя и число тактов уже созданного эксперимента не меняются. Демо пользователь не становится администратором.

## Обновление и диагностика

Перед обновлением рабочей системы сделайте резервную копию БД. Затем получите изменения и пересоберите контейнеры:

```bash
git pull --ff-only origin main
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml up -d --build
```

Миграции применяются до запуска новых контейнеров API и обработчиков. Проверить состояние и журналы можно командами:

```bash
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml ps -a
sudo docker compose --env-file .env.deploy -f compose.deploy.yaml logs --tail=100 api worker web migrate
```

Если `migrate` завершился с ошибкой, проверьте `DATABASE_URL_DOCKER` и состояние `db`. Если сайт открывается, но такты не выполняются, проверьте журнал `worker`.

Для остановки используйте `sudo docker compose --env-file .env.deploy -f compose.deploy.yaml down`. Тома при этом сохраняются. Команда `down -v` удаляет тома вместе с данными. Локальный запуск без контейнеров приложения описан в [README](../README.md); проверка системы описана в [ПМИ](PMI.md).
