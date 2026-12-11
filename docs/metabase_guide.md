# Работа с Metabase (русский интерфейс)

## Подключение к PostgreSQL

1. Проверьте, что Metabase поднялся (`docker compose ps`), и откройте http://localhost:3000.
2. При первом входе выберите русский язык, заведите локальную учетку администратора и на шаге «Добавьте свои данные» выберите PostgreSQL:
   - Отображаемое имя: `Sales DB (PostgreSQL)`
   - Хост: `postgres` (если Metabase запускается вне Docker — `localhost`)
   - Порт: `5432`
   - Имя базы данных: `sales_db`
   - Имя пользователя: `postgres`
   - Пароль: `postgres`
3. Нажмите «Подключить базу данных», затем «Завершить».

Если таблицы и представления не сразу появились в списке, зайдите в шестеренку (правый верхний угол) → Настройки администратора → Базы данных → `Sales DB (PostgreSQL)` → Синхронизировать схему базы данных сейчас.

## Вариант 1. Заполнить все автоматически скриптом

Чтобы не кликать 20 графиков руками, запустите скрипт из корня проекта (нужен только обычный Python 3):

```bash
python3 metabase/setup_dashboards.py
```

Если вы уже создали пользователя в браузере, скрипт спросит Email и Пароль (их можно передать сразу через `--email` и `--password`). Если Metabase только что поднят после `docker compose down -v`, скрипт сам пройдет первичную настройку и подключит `sales_db`. В итоге в коллекции «Лабораторная работа №5 — Витрины» появятся все 6 дашбордов и 20 графиков, а в консоль выведутся прямые ссылки на них.

## Вариант 2. Собрать графики вручную

1. Нажмите «+ Новый» → «Вопрос».
2. Выберите `Sales DB (PostgreSQL)` → `Public` → нужное представление `Vw Mart ...`.
   Metabase показывает исходную таблицу `Raw Sales` и все 20 `VIEW` одним списком и меняет `_` на пробелы (например, `vw_mart_products_top10` выглядит как `Vw Mart Products Top10`). Проще всего вбивать в поиск префикс витрины: `products`, `customers`, `time`, `stores`, `suppliers` или `quality`.
3. Нажмите «Визуализировать».
4. Внизу слева нажмите «Визуализация» и выберите тип графика.
5. Рядом нажмите шестеренку («Настройки» → «Данные» / «Оси»), укажите колонки и нажмите «Готово».
6. Нажмите «Сохранить» в правом верхнем углу — при сохранении график можно сразу положить на существующий или новый дашборд («+ Новый» → «Дашборд» → «Создать»).

В исходных CSV-файлах в поле `product_name` всего 3 общих названия (`Bird Cage`, `Dog Food`, `Cat Toy`), поэтому в витринах по товарам используется комбинация с брендом и категорией — готовая колонка `product_label`.

### 1. Витрина продаж по продуктам

- Топ-10 самых продаваемых продуктов: `Vw Mart Products Top10` (`vw_mart_products_top10`)
  Тип: Горизонтальная или Столбцы. Ось X — `product_label`, Ось Y — `total_quantity_sold` (при желании можно добавить `total_revenue`).
- Общая выручка по категориям: `Vw Mart Products Revenue By Category` (`vw_mart_products_revenue_by_category`)
  Тип: Круговая или Столбцы. Измерение — `product_category`, Метрика — `total_revenue` (доля в % есть в `revenue_share_pct`).
- Средний рейтинг и количество отзывов по продуктам: `Vw Mart Products Rating Reviews` (`vw_mart_products_rating_reviews`)
  Тип: Точечная или Таблица. Ось X — `avg_rating`, Ось Y — `total_reviews`.

### 2. Витрина продаж по клиентам

- Топ-10 клиентов по сумме покупок: `Vw Mart Customers Top10` (`vw_mart_customers_top10`)
  Тип: Горизонтальная или Таблица. Ось X — `customer_name` (или `customer_email`), Ось Y — `total_spent`.
- Распределение клиентов по странам: `Vw Mart Customers By Country` (`vw_mart_customers_by_country`)
  Тип: Карта (Тип карты — Карта регионов, Поле региона — `customer_country`, Поле метрики — `customers_count`) или Горизонтальная для топ-стран.
- Средний чек для каждого клиента: `Vw Mart Customers Avg Check` (`vw_mart_customers_avg_check`)
  Тип: Таблица (колонки `customer_name`, `customer_country`, `orders_count`, `total_spent`, `avg_check`, сортировка по `avg_check`) или Столбцы.

### 3. Витрина продаж по времени

- Месячные и годовые тренды продаж: `Vw Mart Time Monthly Yearly Trends` (`vw_mart_time_monthly_yearly_trends`)
  Тип: Линейная или Комбо. Ось X — `period_start` (или `year_month`), Ось Y — `total_revenue` и/или `orders_count`. Годовую выручку за 2021 год (`yearly_total_revenue`) можно дополнительно вывести типом Число.
- Сравнение выручки за разные периоды:
  - Месяц к месяцу: `Vw Mart Time Period Comparison` (`vw_mart_time_period_comparison`) — Столбцы или Линейная (Ось X — `year_month`, Ось Y — `total_revenue` и `prev_month_revenue`), либо Таблица с `mom_growth_pct`.
  - Квартал к кварталу: `Vw Mart Time Quarterly Comparison` (`vw_mart_time_quarterly_comparison`) — Столбцы (Ось X — `quarter_label`, Ось Y — `total_revenue`) или Таблица с `qoq_diff` и `qoq_growth_pct`.
- Средний размер заказа по месяцам: `Vw Mart Time Avg Order By Month` (`vw_mart_time_avg_order_by_month`)
  Тип: Линейная или Столбцы. Ось X — `period_start` (или `year_month`), Ось Y — `avg_order_revenue` (и при желании `avg_order_quantity`).

### 4. Витрина продаж по магазинам

- Топ-5 магазинов с наибольшей выручкой: `Vw Mart Stores Top5` (`vw_mart_stores_top5`)
  Тип: Столбцы или Горизонтальная. Ось X — `store_name`, Ось Y — `total_revenue`.
- Распределение продаж по городам и странам: `Vw Mart Stores By Location` (`vw_mart_stores_by_location`)
  Тип: Карта (Карта регионов, Поле региона — `store_country`, Поле метрики — `total_revenue`) или Таблица по `store_country` и `store_city`.
- Средний чек для каждого магазина: `Vw Mart Stores Avg Check` (`vw_mart_stores_avg_check`)
  Тип: Таблица или Столбцы. Ось X — `store_name`, Ось Y — `avg_check`.

### 5. Витрина продаж по поставщикам

- Топ-5 поставщиков с наибольшей выручкой: `Vw Mart Suppliers Top5` (`vw_mart_suppliers_top5`)
  Тип: Столбцы или Горизонтальная. Ось X — `supplier_name`, Ось Y — `total_revenue`.
- Средняя цена товаров от каждого поставщика: `Vw Mart Suppliers Avg Price` (`vw_mart_suppliers_avg_price`)
  Тип: Таблица или Столбцы (`supplier_name`, `avg_product_price`, `min_product_price`, `max_product_price`, `sales_count`).
- Распределение продаж по странам поставщиков: `Vw Mart Suppliers By Country` (`vw_mart_suppliers_by_country`)
  Тип: Карта (Карта регионов, Поле региона — `supplier_country`, Поле метрики — `total_revenue`) или Горизонтальная.

### 6. Витрина качества продукции

- Продукты с наивысшим и наименьшим рейтингом: `Vw Mart Quality Top Bottom Rated` (`vw_mart_quality_top_bottom_rated`)
  Тип: Горизонтальная (с группировкой по `rating_group`: `highest` / `lowest`) или Таблица. Ось X — `product_label`, Ось Y — `avg_rating`.
- Корреляция между рейтингом и объемом продаж:
  - Коэффициент корреляции: `Vw Mart Quality Rating Sales Corr` (`vw_mart_quality_rating_sales_corr`) — Таблица с `corr_rating_quantity` и `corr_rating_revenue` (по всей базе `ALL` и по категориям).
  - Распределение по диапазонам рейтинга: `Vw Mart Quality Rating Buckets` (`vw_mart_quality_rating_buckets`) — Столбцы (Ось X — `rating_bucket`, Ось Y — `total_quantity_sold` или `avg_quantity_per_order`).
- Продукты с наибольшим количеством отзывов: `Vw Mart Quality Most Reviewed` (`vw_mart_quality_most_reviewed`)
  Тип: Горизонтальная или Столбцы. Ось X — `product_label`, Ось Y — `total_reviews`.
