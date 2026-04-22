import csv
import json
import time
import logging
from kafka import KafkaProducer

logging.basicConfig(level=logging.INFO)
KAFKA_BOOTSTRAP = "localhost:9092"
TOPIC = "raw-data"

producer = KafkaProducer(
    bootstrap_servers=KAFKA_BOOTSTRAP,
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    acks="all"
)

def send_batch(csv_path, delay=0.05):
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, 1):
            row["source"] = "batch"
            row["ingested_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            producer.send(TOPIC, value=row)
            if i % 1000 == 0:
                logging.info(f"Отправлено {i} записей...")
            time.sleep(delay)
    producer.flush()
    logging.info("Batch producer завершил работу.")

if __name__ == "__main__":
    send_batch("dataset.csv")