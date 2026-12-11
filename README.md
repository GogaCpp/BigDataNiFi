# BigDataNiFi

Лабораторная работа №5 по анализу больших данных. Читаем 10 исходных CSV из `исходные данные/` (10 000 строк), шлем построчно в JSON в Kafka, Apache NiFi в потоковом режиме перекладывает сырые данные в PostgreSQL, поверх таблицы висят 6 SQL-витрин (`VIEW`), а графики строятся в Metabase.

## Что внутри

- `docker-compose.yml` — PostgreSQL 16, Apache Kafka 3.7.0 (KRaft), продюсер, Apache NiFi 1.28.1, `nifi-init` и Metabase
- `исходные данные/` — 10 файлов `MOCK_DATA*.csv` по 1000 строк
- `producer/producer.py` — скрипт, который читает CSV и отправляет JSON в топик `mock_data`
- `nifi/Dockerfile` — образ NiFi с JDBC-драйвером PostgreSQL (`postgresql-42.7.4.jar`)
- `nifi/setup_flow.py` — скрипт настройки и запуска потока через NiFi REST API
- `nifi/flow/kafka-to-postgres-flow.json` — выгруженный flow, если нужно импортировать руками через UI
- `sql/init.sql`, `sql/marts.sql`, `sql/data_quality.sql` — таблица `raw_sales`, 20 представлений под 6 витрин и проверка качества данных
- `metabase/setup_dashboards.py` — скрипт, который сам заводит в Metabase все 6 дашбордов и 20 графиков
- `docs/metabase_guide.md` — инструкция по настройке Metabase вручную (под русский интерфейс)

## Запуск

Клонируем репозиторий и поднимаем стек:

```bash
git clone <URL_репозитория>
cd BigDataNiFi
docker compose up -d --build
```

Первый старт займет пару минут (NiFi долго поднимается), после чего `nifi-init` сам создаст и запустит поток. Проверить состояние можно так:

```bash
docker compose ps
docker compose logs producer
docker compose logs nifi-init
```

`bigdata-postgres`, `bigdata-kafka` и `bigdata-nifi` должны быть в статусе `healthy`, `bigdata-metabase` — `Up`, а `bigdata-producer` и `bigdata-nifi-init` завершаются с кодом `Exited (0)`.

Сервисы после запуска:
- NiFi UI: http://localhost:8080/nifi (поднят без авторизации по HTTP)
- Metabase: http://localhost:3000
- PostgreSQL: `localhost:5432`, база `sales_db`, логин/пароль `postgres` / `postgres`
- Kafka: `localhost:29092` (внутри Docker-сети — `kafka:9092`)

Остановка контейнеров:

```bash
docker compose down      # с сохранением данных в томах
docker compose down -v   # полный сброс вместе с БД и Metabase
```

## Продюсер Kafka

`producer/producer.py` читает файлы через `csv.DictReader` (чтобы не ломаться на переносах строк внутри `product_description`), пустые ячейки превращает в `null`, приводит числа к `int`/`float`, а даты `M/D/YYYY` переводит в `YYYY-MM-DD`. Каждая строка уходит отдельным JSON-сообщением в топик `mock_data`.

Если нужно прогнать данные еще раз при уже запущенном стеке:

```bash
docker compose run --rm producer
```

Для эмуляции медленного потока можно добавить задержку в миллисекундах между сообщениями:

```bash
docker compose run --rm -e SEND_DELAY_MS=10 producer
```

Посмотреть, что лежит в топике Kafka:

```bash
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 \
  --topic mock_data \
  --from-beginning \
  --max-messages 3
```

## Apache NiFi

По умолчанию все настраивает контейнер `nifi-init` через [setup_flow.py](nifi/setup_flow.py). В группе `Kafka to PostgreSQL Streaming` создаются:
- контроллеры `PostgreSQL Connection Pool` (`DBCPConnectionPool`, драйвер в `/opt/nifi/nifi-current/drivers/postgresql-42.7.4.jar`) и `Sales JSON Tree Reader` (`JsonTreeReader` с явной Avro-схемой на все 50 полей и форматом даты `yyyy-MM-dd`);
- процессор `ConsumeKafka_2_6` (читает топик `mock_data`, `group.id = nifi-postgres-consumer`, `auto.offset.reset = earliest`);
- процессор `PutDatabaseRecord` (`INSERT` в `public.raw_sales`, ветка `success` авто-терминирована, а `failure` и `retry` уходят в `Log Failed FlowFiles`).

Перезапустить инициализацию потока при необходимости:

```bash
docker compose up --no-deps --force-recreate nifi-init
```

Если хочется загрузить поток руками через UI:
1. Откройте http://localhost:8080/nifi и перетащите на полотно `Process Group`.
2. Нажмите на иконку загрузки файла и выберите `nifi/flow/kafka-to-postgres-flow.json`.
3. Зайдите внутрь группы (двойной клик) → `Configure → Controller Services`, откройте настройки `PostgreSQL Connection Pool` и заново введите пароль `postgres` (NiFi при экспорте сбрасывает пароли).
4. Включите оба контроллера (кнопка с молнией) и запустите группу (`Start`).

## SQL-витрины и проверка данных

Сырые записи без агрегаций складываются в таблицу `public.raw_sales` ([sql/init.sql](sql/init.sql)). Поверх нее в [sql/marts.sql](sql/marts.sql) создано 20 представлений для всех 6 витрин:

1. Витрина продаж по продуктам: `vw_mart_products_top10`, `vw_mart_products_revenue_by_category`, `vw_mart_products_rating_reviews`
2. Витрина продаж по клиентам: `vw_mart_customers_top10`, `vw_mart_customers_by_country`, `vw_mart_customers_avg_check`
3. Витрина продаж по времени: `vw_mart_time_monthly_yearly_trends`, `vw_mart_time_period_comparison`, `vw_mart_time_quarterly_comparison`, `vw_mart_time_avg_order_by_month`
4. Витрина продаж по магазинам: `vw_mart_stores_top5`, `vw_mart_stores_by_location`, `vw_mart_stores_avg_check`
5. Витрина продаж по поставщикам: `vw_mart_suppliers_top5`, `vw_mart_suppliers_avg_price`, `vw_mart_suppliers_by_country`
6. Витрина качества продукции: `vw_mart_quality_top_bottom_rated`, `vw_mart_quality_rating_sales_corr`, `vw_mart_quality_rating_buckets`, `vw_mart_quality_most_reviewed`

Проверить загрузку и качество данных:

```bash
docker compose exec -T postgres psql -U postgres -d sales_db < sql/data_quality.sql
```

После полного прогона должно получиться: 10 000 строк (`unique_record_ids = 10000`), даты продаж с `2021-01-01` по `2021-12-30`, нули по всем обязательным колонкам в проверке `NULL` (пустые значения в исходниках есть только в `customer_postal_code`, `seller_postal_code` и `store_state`), нули по битым ценам/рейтингам/количествам и непустые строки во всех 20 вьюшках.

## Metabase

Откройте http://localhost:3000, выберите русский язык и на шаге «Добавьте свои данные» подключите PostgreSQL (`Хост: postgres`, `Порт: 5432`, `Имя базы данных: sales_db`, `Имя пользователя: postgres`, `Пароль: postgres`).

Дальше есть два варианта:
- быстрый — запустить скрипт `python3 metabase/setup_dashboards.py`, он сам создаст все 6 дашбордов и 20 графиков;
- ручной — накликать графики самому через «+ Новый» → «Вопрос» → `Sales DB (PostgreSQL)` → `Public` → `Vw Mart ...` по инструкции в [docs/metabase_guide.md](docs/metabase_guide.md).
