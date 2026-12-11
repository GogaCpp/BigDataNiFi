import argparse
import getpass
import json
import os
import sys
import time
import urllib.error
import urllib.request

COLLECTION_NAME = "Лабораторная работа №5 — Витрины"

DASHBOARDS = [
    {
        "name": "1. Витрина продаж по продуктам",
        "description": "Анализ выручки, количества продаж и популярности продуктов",
        "cards": [
            {
                "name": "Топ-10 самых продаваемых продуктов",
                "view": "vw_mart_products_top10",
                "display": "row",
                "visualization_settings": {
                    "graph.dimensions": ["product_label"],
                    "graph.metrics": ["total_quantity_sold"],
                },
                "layout": {"row": 0, "col": 0, "size_x": 14, "size_y": 8},
            },
            {
                "name": "Общая выручка по категориям продуктов",
                "view": "vw_mart_products_revenue_by_category",
                "display": "pie",
                "visualization_settings": {
                    "pie.dimension": "product_category",
                    "pie.metric": "total_revenue",
                    "pie.show_legend": True,
                    "pie.percent_visibility": "inside",
                },
                "layout": {"row": 0, "col": 14, "size_x": 10, "size_y": 8},
            },
            {
                "name": "Средний рейтинг и количество отзывов по продуктам",
                "view": "vw_mart_products_rating_reviews",
                "display": "scatter",
                "visualization_settings": {
                    "graph.dimensions": ["avg_rating"],
                    "graph.metrics": ["total_reviews"],
                },
                "layout": {"row": 8, "col": 0, "size_x": 24, "size_y": 8},
            },
        ],
    },
    {
        "name": "2. Витрина продаж по клиентам",
        "description": "Анализ покупательского поведения и сегментация клиентов",
        "cards": [
            {
                "name": "Топ-10 клиентов по сумме покупок",
                "view": "vw_mart_customers_top10",
                "display": "row",
                "visualization_settings": {
                    "graph.dimensions": ["customer_name"],
                    "graph.metrics": ["total_spent"],
                },
                "layout": {"row": 0, "col": 0, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Распределение клиентов по странам",
                "view": "vw_mart_customers_by_country",
                "display": "map",
                "visualization_settings": {
                    "map.type": "region",
                    "map.region": "world_countries",
                    "map.dimension": "customer_country",
                    "map.metric": "customers_count",
                },
                "layout": {"row": 0, "col": 12, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Средний чек для каждого клиента",
                "view": "vw_mart_customers_avg_check",
                "display": "table",
                "visualization_settings": {},
                "layout": {"row": 8, "col": 0, "size_x": 24, "size_y": 8},
            },
        ],
    },
    {
        "name": "3. Витрина продаж по времени",
        "description": "Анализ сезонности и трендов продаж",
        "cards": [
            {
                "name": "Месячные и годовые тренды продаж",
                "view": "vw_mart_time_monthly_yearly_trends",
                "display": "line",
                "visualization_settings": {
                    "graph.dimensions": ["period_start"],
                    "graph.metrics": ["total_revenue"],
                },
                "layout": {"row": 0, "col": 0, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Средний размер заказа по месяцам",
                "view": "vw_mart_time_avg_order_by_month",
                "display": "line",
                "visualization_settings": {
                    "graph.dimensions": ["period_start"],
                    "graph.metrics": ["avg_order_revenue"],
                },
                "layout": {"row": 0, "col": 12, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Сравнение выручки: месяц к месяцу (MoM)",
                "view": "vw_mart_time_period_comparison",
                "display": "bar",
                "visualization_settings": {
                    "graph.dimensions": ["year_month"],
                    "graph.metrics": ["total_revenue", "prev_month_revenue"],
                },
                "layout": {"row": 8, "col": 0, "size_x": 14, "size_y": 8},
            },
            {
                "name": "Сравнение выручки по кварталам (QoQ)",
                "view": "vw_mart_time_quarterly_comparison",
                "display": "bar",
                "visualization_settings": {
                    "graph.dimensions": ["quarter_label"],
                    "graph.metrics": ["total_revenue"],
                },
                "layout": {"row": 8, "col": 14, "size_x": 10, "size_y": 8},
            },
        ],
    },
    {
        "name": "4. Витрина продаж по магазинам",
        "description": "Анализ эффективности магазинов",
        "cards": [
            {
                "name": "Топ-5 магазинов с наибольшей выручкой",
                "view": "vw_mart_stores_top5",
                "display": "bar",
                "visualization_settings": {
                    "graph.dimensions": ["store_name"],
                    "graph.metrics": ["total_revenue"],
                },
                "layout": {"row": 0, "col": 0, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Средний чек по магазинам",
                "view": "vw_mart_stores_avg_check",
                "display": "table",
                "visualization_settings": {},
                "layout": {"row": 0, "col": 12, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Распределение продаж по городам и странам",
                "view": "vw_mart_stores_by_location",
                "display": "table",
                "visualization_settings": {},
                "layout": {"row": 8, "col": 0, "size_x": 24, "size_y": 8},
            },
        ],
    },
    {
        "name": "5. Витрина продаж по поставщикам",
        "description": "Анализ эффективности поставщиков",
        "cards": [
            {
                "name": "Топ-5 поставщиков с наибольшей выручкой",
                "view": "vw_mart_suppliers_top5",
                "display": "bar",
                "visualization_settings": {
                    "graph.dimensions": ["supplier_name"],
                    "graph.metrics": ["total_revenue"],
                },
                "layout": {"row": 0, "col": 0, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Распределение продаж по странам поставщиков",
                "view": "vw_mart_suppliers_by_country",
                "display": "map",
                "visualization_settings": {
                    "map.type": "region",
                    "map.region": "world_countries",
                    "map.dimension": "supplier_country",
                    "map.metric": "total_revenue",
                },
                "layout": {"row": 0, "col": 12, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Средняя цена товаров по поставщикам",
                "view": "vw_mart_suppliers_avg_price",
                "display": "table",
                "visualization_settings": {},
                "layout": {"row": 8, "col": 0, "size_x": 24, "size_y": 8},
            },
        ],
    },
    {
        "name": "6. Витрина качества продукции",
        "description": "Анализ отзывов и рейтингов товаров",
        "cards": [
            {
                "name": "Продукты с наивысшим и наименьшим рейтингом",
                "view": "vw_mart_quality_top_bottom_rated",
                "display": "row",
                "visualization_settings": {
                    "graph.dimensions": ["product_label"],
                    "graph.metrics": ["avg_rating"],
                },
                "layout": {"row": 0, "col": 0, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Продукты с наибольшим количеством отзывов",
                "view": "vw_mart_quality_most_reviewed",
                "display": "row",
                "visualization_settings": {
                    "graph.dimensions": ["product_label"],
                    "graph.metrics": ["total_reviews"],
                },
                "layout": {"row": 0, "col": 12, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Продажи по диапазонам рейтинга",
                "view": "vw_mart_quality_rating_buckets",
                "display": "bar",
                "visualization_settings": {
                    "graph.dimensions": ["rating_bucket"],
                    "graph.metrics": ["total_quantity_sold"],
                },
                "layout": {"row": 8, "col": 0, "size_x": 12, "size_y": 8},
            },
            {
                "name": "Корреляция между рейтингом и объемом продаж",
                "view": "vw_mart_quality_rating_sales_corr",
                "display": "table",
                "visualization_settings": {},
                "layout": {"row": 8, "col": 12, "size_x": 12, "size_y": 8},
            },
        ],
    },
]


def api_request(base_url: str, method: str, path: str, payload=None, session_id: str | None = None):
    url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
    data = None
    headers = {"Accept": "application/json"}
    if session_id:
        headers["X-Metabase-Session"] = session_id
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} {method} {url}: {err_body}") from exc


def wait_for_metabase(base_url: str) -> None:
    for attempt in range(1, 61):
        try:
            health = api_request(base_url, "GET", "/api/health")
            if health.get("status") == "ok":
                print(f"[metabase] Metabase доступен по адресу {base_url}")
                return
        except Exception as exc:
            print(f"[metabase] Ожидание запуска Metabase ({attempt}/60): {exc}")
        time.sleep(2)
    raise RuntimeError("Metabase не ответил вовремя")


def authenticate_or_setup(
    base_url: str,
    email: str,
    password: str,
    pg_host: str,
    pg_port: int,
    pg_db: str,
    pg_user: str,
    pg_password: str,
) -> str:
    props = api_request(base_url, "GET", "/api/session/properties")
    has_setup = bool(props.get("has-user-setup"))
    setup_token = props.get("setup-token")

    if not has_setup and setup_token:
        admin_email = email or "admin@local.dev"
        admin_password = password or "Admin1234!"
        resp = api_request(
            base_url,
            "POST",
            "/api/setup",
            {
                "token": setup_token,
                "user": {
                    "first_name": "Admin",
                    "last_name": "User",
                    "email": admin_email,
                    "password": admin_password,
                    "site_name": "BigDataNiFi",
                },
                "prefs": {
                    "site_name": "BigDataNiFi",
                    "site_locale": "ru",
                    "allow_tracking": False,
                },
                "database": {
                    "engine": "postgres",
                    "name": "Sales DB (PostgreSQL)",
                    "details": {
                        "host": pg_host,
                        "port": pg_port,
                        "dbname": pg_db,
                        "user": pg_user,
                        "password": pg_password,
                        "ssl": False,
                    },
                },
            },
        )
        print(
            f"[metabase] Первичная настройка выполнена. Логин: {admin_email} / Пароль: {admin_password}"
        )
        return resp["id"]

    if not email:
        email = input("Email в Metabase: ").strip()
    if not password:
        password = getpass.getpass("Пароль в Metabase: ")

    resp = api_request(
        base_url,
        "POST",
        "/api/session",
        {"username": email, "password": password},
    )
    print(f"[metabase] Успешная авторизация под {email}")
    return resp["id"]


def ensure_database(
    base_url: str,
    session_id: str,
    pg_host: str,
    pg_port: int,
    pg_db: str,
    pg_user: str,
    pg_password: str,
) -> int:
    dbs_resp = api_request(base_url, "GET", "/api/database", session_id=session_id)
    dbs = dbs_resp.get("data", dbs_resp) if isinstance(dbs_resp, dict) else dbs_resp

    for db in dbs:
        if db.get("engine") == "postgres":
            details = db.get("details") or {}
            if details.get("dbname") == pg_db or "sales" in db.get("name", "").lower():
                db_id = db["id"]
                print(f"[metabase] Найдена существующая БД '{db['name']}' (id={db_id})")
                try:
                    api_request(base_url, "POST", f"/api/database/{db_id}/sync_schema", session_id=session_id)
                except Exception:
                    pass
                return db_id

    created = api_request(
        base_url,
        "POST",
        "/api/database",
        {
            "engine": "postgres",
            "name": "Sales DB (PostgreSQL)",
            "details": {
                "host": pg_host,
                "port": pg_port,
                "dbname": pg_db,
                "user": pg_user,
                "password": pg_password,
                "ssl": False,
            },
        },
        session_id=session_id,
    )
    db_id = created["id"]
    print(f"[metabase] Подключена БД 'Sales DB (PostgreSQL)' (id={db_id})")
    try:
        api_request(base_url, "POST", f"/api/database/{db_id}/sync_schema", session_id=session_id)
    except Exception:
        pass
    return db_id


def ensure_collection(base_url: str, session_id: str) -> int:
    cols = api_request(base_url, "GET", "/api/collection", session_id=session_id)
    for col in cols:
        if col.get("name") == COLLECTION_NAME and not col.get("archived"):
            print(f"[metabase] Используется коллекция '{COLLECTION_NAME}' (id={col['id']})")
            return col["id"]

    created = api_request(
        base_url,
        "POST",
        "/api/collection",
        {
            "name": COLLECTION_NAME,
            "description": "Автоматически созданные витрины по продажам",
        },
        session_id=session_id,
    )
    print(f"[metabase] Создана коллекция '{COLLECTION_NAME}' (id={created['id']})")
    return created["id"]


def get_collection_items(base_url: str, session_id: str, collection_id: int):
    resp = api_request(
        base_url,
        "GET",
        f"/api/collection/{collection_id}/items",
        session_id=session_id,
    )
    items = resp.get("data", resp) if isinstance(resp, dict) else resp
    existing_cards = {}
    existing_dashboards = {}
    for item in items:
        if item.get("model") == "card":
            existing_cards[item["name"]] = item["id"]
        elif item.get("model") == "dashboard":
            existing_dashboards[item["name"]] = item["id"]
    return existing_cards, existing_dashboards


def upsert_card(
    base_url: str,
    session_id: str,
    db_id: int,
    collection_id: int,
    existing_cards: dict[str, int],
    card_spec: dict,
) -> int:
    payload = {
        "name": card_spec["name"],
        "display": card_spec["display"],
        "collection_id": collection_id,
        "dataset_query": {
            "database": db_id,
            "type": "native",
            "native": {
                "query": f"SELECT * FROM public.{card_spec['view']};",
                "template-tags": {},
            },
        },
        "visualization_settings": card_spec["visualization_settings"],
    }

    if card_spec["name"] in existing_cards:
        card_id = existing_cards[card_spec["name"]]
        api_request(base_url, "PUT", f"/api/card/{card_id}", payload, session_id=session_id)
        return card_id

    created = api_request(base_url, "POST", "/api/card", payload, session_id=session_id)
    card_id = created["id"]
    existing_cards[card_spec["name"]] = card_id
    return card_id


def upsert_dashboard(
    base_url: str,
    session_id: str,
    collection_id: int,
    existing_dashboards: dict[str, int],
    dash_spec: dict,
    dashcards_payload: list[dict],
) -> int:
    name = dash_spec["name"]
    if name in existing_dashboards:
        dash_id = existing_dashboards[name]
    else:
        created = api_request(
            base_url,
            "POST",
            "/api/dashboard",
            {
                "name": name,
                "description": dash_spec["description"],
                "collection_id": collection_id,
            },
            session_id=session_id,
        )
        dash_id = created["id"]
        existing_dashboards[name] = dash_id

    api_request(
        base_url,
        "PUT",
        f"/api/dashboard/{dash_id}",
        {
            "name": name,
            "description": dash_spec["description"],
            "dashcards": dashcards_payload,
        },
        session_id=session_id,
    )
    return dash_id


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Автоматическое создание 6 дашбордов и 20 отчетов в Metabase"
    )
    parser.add_argument("--url", default=os.environ.get("METABASE_URL", "http://localhost:3000"))
    parser.add_argument("--email", default=os.environ.get("METABASE_EMAIL", ""))
    parser.add_argument("--password", default=os.environ.get("METABASE_PASSWORD", ""))
    parser.add_argument("--pg-host", default=os.environ.get("POSTGRES_HOST", "postgres"))
    parser.add_argument("--pg-port", type=int, default=int(os.environ.get("POSTGRES_PORT", "5432")))
    parser.add_argument("--pg-db", default=os.environ.get("POSTGRES_DB", "sales_db"))
    parser.add_argument("--pg-user", default=os.environ.get("POSTGRES_USER", "postgres"))
    parser.add_argument("--pg-password", default=os.environ.get("POSTGRES_PASSWORD", "postgres"))
    args = parser.parse_args()

    wait_for_metabase(args.url)
    session_id = authenticate_or_setup(
        base_url=args.url,
        email=args.email,
        password=args.password,
        pg_host=args.pg_host,
        pg_port=args.pg_port,
        pg_db=args.pg_db,
        pg_user=args.pg_user,
        pg_password=args.pg_password,
    )
    db_id = ensure_database(
        base_url=args.url,
        session_id=session_id,
        pg_host=args.pg_host,
        pg_port=args.pg_port,
        pg_db=args.pg_db,
        pg_user=args.pg_user,
        pg_password=args.pg_password,
    )
    collection_id = ensure_collection(args.url, session_id)
    existing_cards, existing_dashboards = get_collection_items(args.url, session_id, collection_id)

    created_urls = []
    total_cards = 0

    for dash_spec in DASHBOARDS:
        dashcards = []
        for idx, card_spec in enumerate(dash_spec["cards"], start=1):
            card_id = upsert_card(
                base_url=args.url,
                session_id=session_id,
                db_id=db_id,
                collection_id=collection_id,
                existing_cards=existing_cards,
                card_spec=card_spec,
            )
            total_cards += 1
            layout = card_spec["layout"]
            dashcards.append(
                {
                    "id": -idx,
                    "card_id": card_id,
                    "row": layout["row"],
                    "col": layout["col"],
                    "size_x": layout["size_x"],
                    "size_y": layout["size_y"],
                    "visualization_settings": {},
                }
            )

        dash_id = upsert_dashboard(
            base_url=args.url,
            session_id=session_id,
            collection_id=collection_id,
            existing_dashboards=existing_dashboards,
            dash_spec=dash_spec,
            dashcards_payload=dashcards,
        )
        dash_url = f"{args.url.rstrip('/')}/dashboard/{dash_id}"
        created_urls.append((dash_spec["name"], dash_url))
        print(f"[metabase] Готов дашборд: {dash_spec['name']} -> {dash_url}")

    print(
        f"\nГотово! Создано/обновлено {len(created_urls)} дашбордов и {total_cards} графиков в коллекции '{COLLECTION_NAME}'."
    )
    for name, url in created_urls:
        print(f"  - {name}: {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
