import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

PROCESS_GROUP_NAME = "Kafka to PostgreSQL Streaming"
PG_DRIVER_PATH = "/opt/nifi/nifi-current/drivers/postgresql-42.7.4.jar"

AVRO_SCHEMA = {
    "type": "record",
    "name": "RawSaleRecord",
    "namespace": "com.bigdatanifi",
    "fields": [
        {"name": "id", "type": ["null", "int"], "default": None},
        {"name": "customer_first_name", "type": ["null", "string"], "default": None},
        {"name": "customer_last_name", "type": ["null", "string"], "default": None},
        {"name": "customer_age", "type": ["null", "int"], "default": None},
        {"name": "customer_email", "type": ["null", "string"], "default": None},
        {"name": "customer_country", "type": ["null", "string"], "default": None},
        {"name": "customer_postal_code", "type": ["null", "string"], "default": None},
        {"name": "customer_pet_type", "type": ["null", "string"], "default": None},
        {"name": "customer_pet_name", "type": ["null", "string"], "default": None},
        {"name": "customer_pet_breed", "type": ["null", "string"], "default": None},
        {"name": "seller_first_name", "type": ["null", "string"], "default": None},
        {"name": "seller_last_name", "type": ["null", "string"], "default": None},
        {"name": "seller_email", "type": ["null", "string"], "default": None},
        {"name": "seller_country", "type": ["null", "string"], "default": None},
        {"name": "seller_postal_code", "type": ["null", "string"], "default": None},
        {"name": "product_name", "type": ["null", "string"], "default": None},
        {"name": "product_category", "type": ["null", "string"], "default": None},
        {"name": "product_price", "type": ["null", "double"], "default": None},
        {"name": "product_quantity", "type": ["null", "int"], "default": None},
        {
            "name": "sale_date",
            "type": ["null", {"type": "int", "logicalType": "date"}],
            "default": None,
        },
        {"name": "sale_customer_id", "type": ["null", "int"], "default": None},
        {"name": "sale_seller_id", "type": ["null", "int"], "default": None},
        {"name": "sale_product_id", "type": ["null", "int"], "default": None},
        {"name": "sale_quantity", "type": ["null", "int"], "default": None},
        {"name": "sale_total_price", "type": ["null", "double"], "default": None},
        {"name": "store_name", "type": ["null", "string"], "default": None},
        {"name": "store_location", "type": ["null", "string"], "default": None},
        {"name": "store_city", "type": ["null", "string"], "default": None},
        {"name": "store_state", "type": ["null", "string"], "default": None},
        {"name": "store_country", "type": ["null", "string"], "default": None},
        {"name": "store_phone", "type": ["null", "string"], "default": None},
        {"name": "store_email", "type": ["null", "string"], "default": None},
        {"name": "pet_category", "type": ["null", "string"], "default": None},
        {"name": "product_weight", "type": ["null", "double"], "default": None},
        {"name": "product_color", "type": ["null", "string"], "default": None},
        {"name": "product_size", "type": ["null", "string"], "default": None},
        {"name": "product_brand", "type": ["null", "string"], "default": None},
        {"name": "product_material", "type": ["null", "string"], "default": None},
        {"name": "product_description", "type": ["null", "string"], "default": None},
        {"name": "product_rating", "type": ["null", "double"], "default": None},
        {"name": "product_reviews", "type": ["null", "int"], "default": None},
        {
            "name": "product_release_date",
            "type": ["null", {"type": "int", "logicalType": "date"}],
            "default": None,
        },
        {
            "name": "product_expiry_date",
            "type": ["null", {"type": "int", "logicalType": "date"}],
            "default": None,
        },
        {"name": "supplier_name", "type": ["null", "string"], "default": None},
        {"name": "supplier_contact", "type": ["null", "string"], "default": None},
        {"name": "supplier_email", "type": ["null", "string"], "default": None},
        {"name": "supplier_phone", "type": ["null", "string"], "default": None},
        {"name": "supplier_address", "type": ["null", "string"], "default": None},
        {"name": "supplier_city", "type": ["null", "string"], "default": None},
        {"name": "supplier_country", "type": ["null", "string"], "default": None},
    ],
}


def api_request(base_url: str, method: str, path: str, payload=None):
    url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
    data = None
    headers = {"Accept": "application/json"}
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


def wait_for_nifi(base_url: str) -> None:
    for attempt in range(1, 91):
        try:
            about = api_request(base_url, "GET", "/flow/about")
            version = about.get("about", {}).get("version", "unknown")
            print(f"[nifi-init] Connected to NiFi {version} at {base_url}")
            return
        except Exception as exc:
            print(f"[nifi-init] Waiting for NiFi API ({attempt}/90): {exc}")
            time.sleep(3)
    raise RuntimeError("Timed out waiting for NiFi API")


def find_process_group(base_url: str, root_id: str, name: str):
    flow = api_request(base_url, "GET", f"/flow/process-groups/{root_id}")
    pgs = flow.get("processGroupFlow", {}).get("flow", {}).get("processGroups", [])
    for pg in pgs:
        if pg.get("component", {}).get("name") == name:
            return pg
    return None


def enable_controller_service(base_url: str, cs_id: str, name: str) -> None:
    cs = api_request(base_url, "GET", f"/controller-services/{cs_id}")
    current_state = cs.get("component", {}).get("state")
    if current_state != "ENABLED":
        version = cs["revision"]["version"]
        api_request(
            base_url,
            "PUT",
            f"/controller-services/{cs_id}/run-status",
            {"revision": {"version": version}, "state": "ENABLED"},
        )
    for _ in range(30):
        cs = api_request(base_url, "GET", f"/controller-services/{cs_id}")
        comp = cs.get("component", {})
        run_status = cs.get("status", {}).get("runStatus")
        val_status = comp.get("validationStatus")
        if run_status == "ENABLED" and val_status == "VALID":
            print(f"[nifi-init] ControllerService '{name}' is ENABLED and VALID.")
            return
        if val_status == "INVALID":
            errors = comp.get("validationErrors", [])
            raise RuntimeError(f"ControllerService '{name}' INVALID: {errors}")
        time.sleep(1)
    raise RuntimeError(f"Timed out enabling ControllerService '{name}'")


def create_flow(
    base_url: str,
    root_id: str,
    kafka_bootstrap: str,
    kafka_topic: str,
    pg_jdbc_url: str,
    pg_user: str,
    pg_password: str,
) -> str:
    pg_resp = api_request(
        base_url,
        "POST",
        f"/process-groups/{root_id}/process-groups",
        {
            "revision": {"version": 0},
            "component": {
                "name": PROCESS_GROUP_NAME,
                "position": {"x": 300.0, "y": 150.0},
            },
        },
    )
    pg_id = pg_resp["id"]
    print(f"[nifi-init] Created ProcessGroup '{PROCESS_GROUP_NAME}' (id={pg_id})")

    dbcp_resp = api_request(
        base_url,
        "POST",
        f"/process-groups/{pg_id}/controller-services",
        {
            "revision": {"version": 0},
            "component": {
                "type": "org.apache.nifi.dbcp.DBCPConnectionPool",
                "name": "PostgreSQL Connection Pool",
                "properties": {
                    "Database Connection URL": pg_jdbc_url,
                    "Database Driver Class Name": "org.postgresql.Driver",
                    "database-driver-locations": PG_DRIVER_PATH,
                    "Database User": pg_user,
                    "Password": pg_password,
                    "Max Total Connections": "8",
                    "Validation-query": "SELECT 1",
                },
            },
        },
    )
    dbcp_id = dbcp_resp["id"]

    reader_resp = api_request(
        base_url,
        "POST",
        f"/process-groups/{pg_id}/controller-services",
        {
            "revision": {"version": 0},
            "component": {
                "type": "org.apache.nifi.json.JsonTreeReader",
                "name": "Sales JSON Tree Reader",
                "properties": {
                    "schema-access-strategy": "schema-text-property",
                    "schema-text": json.dumps(AVRO_SCHEMA),
                    "Date Format": "yyyy-MM-dd",
                },
            },
        },
    )
    reader_id = reader_resp["id"]

    enable_controller_service(base_url, dbcp_id, "PostgreSQL Connection Pool")
    enable_controller_service(base_url, reader_id, "Sales JSON Tree Reader")

    consume_resp = api_request(
        base_url,
        "POST",
        f"/process-groups/{pg_id}/processors",
        {
            "revision": {"version": 0},
            "component": {
                "type": "org.apache.nifi.processors.kafka.pubsub.ConsumeKafka_2_6",
                "name": "ConsumeKafka_2_6",
                "position": {"x": 100.0, "y": 150.0},
                "config": {
                    "schedulingPeriod": "0 sec",
                    "properties": {
                        "bootstrap.servers": kafka_bootstrap,
                        "topic": kafka_topic,
                        "topic_type": "names",
                        "group.id": "nifi-postgres-consumer",
                        "auto.offset.reset": "earliest",
                        "message-demarcator": "\n",
                        "max.poll.records": "500",
                        "max-uncommit-offset-wait": "1 secs",
                    },
                },
            },
        },
    )
    consume_id = consume_resp["id"]
    print(f"[nifi-init] Created processor ConsumeKafka_2_6 (id={consume_id})")

    put_db_resp = api_request(
        base_url,
        "POST",
        f"/process-groups/{pg_id}/processors",
        {
            "revision": {"version": 0},
            "component": {
                "type": "org.apache.nifi.processors.standard.PutDatabaseRecord",
                "name": "PutDatabaseRecord",
                "position": {"x": 650.0, "y": 150.0},
                "config": {
                    "schedulingPeriod": "0 sec",
                    "autoTerminatedRelationships": ["success"],
                    "properties": {
                        "put-db-record-record-reader": reader_id,
                        "put-db-record-statement-type": "INSERT",
                        "put-db-record-dcbp-service": dbcp_id,
                        "db-type": "PostgreSQL",
                        "put-db-record-schema-name": "public",
                        "put-db-record-table-name": "raw_sales",
                        "put-db-record-translate-field-names": "true",
                        "put-db-record-unmatched-field-behavior": "Ignore Unmatched Fields",
                        "put-db-record-unmatched-column-behavior": "Ignore Unmatched Columns",
                        "rollback-on-failure": "false",
                    },
                },
            },
        },
    )
    put_db_id = put_db_resp["id"]
    print(f"[nifi-init] Created processor PutDatabaseRecord (id={put_db_id})")

    log_resp = api_request(
        base_url,
        "POST",
        f"/process-groups/{pg_id}/processors",
        {
            "revision": {"version": 0},
            "component": {
                "type": "org.apache.nifi.processors.standard.LogAttribute",
                "name": "Log Failed FlowFiles",
                "position": {"x": 650.0, "y": 450.0},
                "config": {
                    "autoTerminatedRelationships": ["success"],
                    "properties": {
                        "Log Level": "warn",
                    },
                },
            },
        },
    )
    log_id = log_resp["id"]
    print(f"[nifi-init] Created processor LogAttribute (id={log_id})")

    api_request(
        base_url,
        "POST",
        f"/process-groups/{pg_id}/connections",
        {
            "revision": {"version": 0},
            "component": {
                "source": {"id": consume_id, "groupId": pg_id, "type": "PROCESSOR"},
                "destination": {"id": put_db_id, "groupId": pg_id, "type": "PROCESSOR"},
                "selectedRelationships": ["success"],
            },
        },
    )
    api_request(
        base_url,
        "POST",
        f"/process-groups/{pg_id}/connections",
        {
            "revision": {"version": 0},
            "component": {
                "source": {"id": put_db_id, "groupId": pg_id, "type": "PROCESSOR"},
                "destination": {"id": log_id, "groupId": pg_id, "type": "PROCESSOR"},
                "selectedRelationships": ["failure", "retry"],
            },
        },
    )
    print("[nifi-init] Connected ConsumeKafka_2_6 -> PutDatabaseRecord -> LogAttribute")
    return pg_id


def ensure_started(base_url: str, pg_id: str) -> None:
    cs_list = api_request(
        base_url, "GET", f"/flow/process-groups/{pg_id}/controller-services"
    ).get("controllerServices", [])
    for cs in cs_list:
        enable_controller_service(
            base_url, cs["id"], cs.get("component", {}).get("name", cs["id"])
        )

    time.sleep(2)
    flow = api_request(base_url, "GET", f"/flow/process-groups/{pg_id}")
    processors = flow.get("processGroupFlow", {}).get("flow", {}).get("processors", [])
    for proc in processors:
        comp = proc.get("component", {})
        if comp.get("validationStatus") == "INVALID":
            raise RuntimeError(
                f"Processor '{comp.get('name')}' INVALID: {comp.get('validationErrors')}"
            )

    api_request(
        base_url,
        "PUT",
        f"/flow/process-groups/{pg_id}",
        {"id": pg_id, "state": "RUNNING"},
    )
    print(f"[nifi-init] Started all processors in ProcessGroup {pg_id}.")


def export_flow(base_url: str, pg_id: str, output_path: str) -> None:
    flow_json = api_request(base_url, "GET", f"/process-groups/{pg_id}/download")
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(flow_json, fh, indent=2, ensure_ascii=False)
    print(f"[nifi-init] Exported flow JSON to {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy and start NiFi Kafka->PostgreSQL flow")
    parser.add_argument("--export", dest="export_path", default=os.environ.get("EXPORT_PATH", ""))
    args = parser.parse_args()

    base_url = os.environ.get("NIFI_API_URL", "http://nifi:8080/nifi-api")
    kafka_bootstrap = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    kafka_topic = os.environ.get("KAFKA_TOPIC", "mock_data")
    pg_jdbc_url = os.environ.get("POSTGRES_JDBC_URL", "jdbc:postgresql://postgres:5432/sales_db")
    pg_user = os.environ.get("POSTGRES_USER", "postgres")
    pg_password = os.environ.get("POSTGRES_PASSWORD", "postgres")

    wait_for_nifi(base_url)

    root = api_request(base_url, "GET", "/flow/process-groups/root")
    root_id = root["processGroupFlow"]["id"]

    existing = find_process_group(base_url, root_id, PROCESS_GROUP_NAME)
    if existing is not None:
        pg_id = existing["id"]
        print(f"[nifi-init] ProcessGroup '{PROCESS_GROUP_NAME}' already exists (id={pg_id}).")
    else:
        pg_id = create_flow(
            base_url=base_url,
            root_id=root_id,
            kafka_bootstrap=kafka_bootstrap,
            kafka_topic=kafka_topic,
            pg_jdbc_url=pg_jdbc_url,
            pg_user=pg_user,
            pg_password=pg_password,
        )

    ensure_started(base_url, pg_id)

    if args.export_path:
        export_flow(base_url, pg_id, args.export_path)

    return 0


if __name__ == "__main__":
    sys.exit(main())
