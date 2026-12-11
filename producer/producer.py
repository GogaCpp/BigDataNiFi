import csv
import glob
import json
import os
import sys
import time
from datetime import datetime

from kafka import KafkaAdminClient, KafkaProducer
from kafka.admin import NewTopic
from kafka.errors import KafkaError, TopicAlreadyExistsError

INT_FIELDS = {
    "id",
    "customer_age",
    "product_quantity",
    "sale_customer_id",
    "sale_seller_id",
    "sale_product_id",
    "sale_quantity",
    "product_reviews",
}

FLOAT_FIELDS = {
    "product_price",
    "sale_total_price",
    "product_weight",
    "product_rating",
}

DATE_FIELDS = {
    "sale_date",
    "product_release_date",
    "product_expiry_date",
}


def transform_row(raw_row: dict) -> dict:
    record = {}
    for key, value in raw_row.items():
        if value is None or value == "":
            record[key] = None
        elif key in INT_FIELDS:
            record[key] = int(value)
        elif key in FLOAT_FIELDS:
            record[key] = float(value)
        elif key in DATE_FIELDS:
            record[key] = datetime.strptime(value, "%m/%d/%Y").strftime("%Y-%m-%d")
        else:
            record[key] = value
    return record


def wait_for_kafka_and_ensure_topic(bootstrap_servers: str, topic: str) -> None:
    servers = [s.strip() for s in bootstrap_servers.split(",") if s.strip()]
    for attempt in range(1, 61):
        admin = None
        try:
            admin = KafkaAdminClient(bootstrap_servers=servers, request_timeout_ms=5000)
            existing = admin.list_topics()
            if topic not in existing:
                try:
                    admin.create_topics(
                        [NewTopic(name=topic, num_partitions=3, replication_factor=1)],
                        validate_only=False,
                    )
                    print(f"[producer] Created topic '{topic}' with 3 partitions.")
                except TopicAlreadyExistsError:
                    pass
            else:
                print(f"[producer] Topic '{topic}' already exists.")
            return
        except KafkaError as exc:
            print(f"[producer] Waiting for Kafka ({attempt}/60): {exc}")
            time.sleep(2)
        finally:
            if admin is not None:
                try:
                    admin.close()
                except Exception:
                    pass
    raise RuntimeError("Could not connect to Kafka broker after 60 attempts")


def main() -> int:
    bootstrap_servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    topic = os.environ.get("KAFKA_TOPIC", "mock_data")
    data_dir = os.environ.get("DATA_DIR", "/data")
    send_delay_ms = float(os.environ.get("SEND_DELAY_MS", "0"))

    csv_files = sorted(glob.glob(os.path.join(data_dir, "*.csv")))
    if not csv_files:
        print(f"[producer] ERROR: No CSV files found in {data_dir}", file=sys.stderr)
        return 1

    print(f"[producer] Found {len(csv_files)} CSV files in {data_dir}")
    wait_for_kafka_and_ensure_topic(bootstrap_servers, topic)

    servers = [s.strip() for s in bootstrap_servers.split(",") if s.strip()]
    producer = KafkaProducer(
        bootstrap_servers=servers,
        value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode("utf-8"),
        acks="all",
        linger_ms=10,
        batch_size=32768,
    )

    total_sent = 0
    try:
        for file_path in csv_files:
            file_count = 0
            with open(file_path, mode="r", encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    record = transform_row(row)
                    producer.send(topic, value=record)
                    file_count += 1
                    total_sent += 1
                    if send_delay_ms > 0:
                        time.sleep(send_delay_ms / 1000.0)
            producer.flush()
            print(
                f"[producer] Sent {file_count} rows from {os.path.basename(file_path)} "
                f"(total={total_sent})"
            )
    finally:
        producer.flush()
        producer.close()

    print(f"[producer] Done. Successfully sent {total_sent} JSON messages to '{topic}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
