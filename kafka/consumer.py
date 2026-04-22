import json
import subprocess
import time
import logging
import os
from datetime import datetime
from kafka import KafkaConsumer

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('consumer_batch.log')
    ]
)
logger = logging.getLogger(__name__)

HDFS_BASE = "/user/cloudera/raw_data"
LOCAL_TMP_DIR = "/tmp/kafka_consumer_tmp"
os.makedirs(LOCAL_TMP_DIR, exist_ok=True)


BATCH_SIZE = 100          # Сохранять по 100 записей в файле
FLUSH_INTERVAL_SEC = 30   

def save_batch_to_hdfs(records: list, source: str, date_str: str, batch_num: int):
    """
    Сохраняет БАТЧ записей в ОДИН файл в HDFS (JSON Lines формат)
    """
    if not records:
        return False
    
    timestamp = int(time.time() * 1000)
    hdfs_dir = f"{HDFS_BASE}/source={source}/date={date_str}"
    hdfs_file = f"{hdfs_dir}/batch_{batch_num}_{timestamp}.jsonl"  # .jsonl = JSON Lines
    local_file = f"{LOCAL_TMP_DIR}/batch_{source}_{batch_num}.jsonl"

    try:
        # 1. Записываем ВСЕ записи в ОДИН файл (JSON Lines: одна строка = один JSON)
        with open(local_file, 'w', encoding='utf-8') as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + '\n')
        
        logger.info(f"📦 Batch saved locally: {len(records)} records → {local_file}")

        # 2. Создаём директорию в HDFS (один раз на всю папку)
        subprocess.run(
            ["hdfs", "dfs", "-mkdir", "-p", hdfs_dir],
            check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )

        # 3. Загружаем ОДИН файл с БАТЧЕМ в HDFS
        result = subprocess.run(
            ["hdfs", "dfs", "-put", "-f", local_file, hdfs_file],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )

        # 4. Удаляем локальный файл
        subprocess.run(["rm", "-f", local_file])

        if result.returncode == 0:
            logger.info(f"✅ Batch uploaded: {hdfs_file} ({len(records)} records)")
            return True
        else:
            logger.error(f"❌ HDFS put failed: {result.stderr.decode().strip()}")
            return False

    except Exception as e:
        logger.error(f"❌ save_batch_to_hdfs error: {e}")
        return False

def main():
    logger.info("🟢 Kafka Consumer (BATCH MODE) started")
    logger.info(f"📊 Batch size: {BATCH_SIZE} records, Flush interval: {FLUSH_INTERVAL_SEC}s")
    
    consumer = KafkaConsumer(
        'raw-data',
        bootstrap_servers='localhost:9092',
        auto_offset_reset='earliest',
        enable_auto_commit=True,
        consumer_timeout_ms=60000  # 60 сек без сообщений = остановка
    )

    # 🔥 БАТЧ-ХРАНИЛИЩЕ: { (source, date_str): [record1, record2, ...] }
    batches = {}
    batch_timers = {}  # { (source, date_str): timestamp_first_record }
    
    stats = {
        'total_received': 0,
        'total_saved': 0,
        'batches_saved': 0,
        'skipped': 0
    }

    logger.info("📡 Listening for messages...")
    start_time = time.time()

    try:
        for msg in consumer:
            try:
                raw = msg.value
                if not raw:
                    stats['skipped'] += 1
                    continue

                # Декодирование
                text_data = raw.decode('utf-8') if isinstance(raw, bytes) else str(raw)
                data = json.loads(text_data)

                # Метаданные
                source = data.get("source", "unknown")
                raw_date = data.get("date") or data.get("ingested_at") or ""
                date_str = raw_date.replace("-", "").replace(" ", "_")[:8] if raw_date else datetime.now().strftime("%Y%m%d")

                key = (source, date_str)
                
                # Добавляем в батч
                if key not in batches:
                    batches[key] = []
                    batch_timers[key] = time.time()
                
                batches[key].append(data)
                stats['total_received'] += 1

                
                current_time = time.time()
                should_flush = False

                # 1. Батч заполнен?
                if len(batches[key]) >= BATCH_SIZE:
                    should_flush = True
                    reason = "batch full"
                
                # 2. Прошло достаточно времени?
                elif (current_time - batch_timers[key]) >= FLUSH_INTERVAL_SEC:
                    should_flush = True
                    reason = "timeout"

                # Сбрасываем батч
                if should_flush:
                    if save_batch_to_hdfs(batches[key], source, date_str, stats['batches_saved']):
                        stats['batches_saved'] += 1
                        stats['total_saved'] += len(batches[key])
                    
                    # Очищаем батч
                    batches[key] = []
                    del batch_timers[key]
                    
                    logger.info(f"📊 Stats: {stats['total_received']} received, {stats['total_saved']} saved ({stats['batches_saved']} batches)")

            except json.JSONDecodeError as e:
                logger.error(f"❌ Bad JSON: {e}")
                stats['skipped'] += 1
            except Exception as e:
                logger.error(f"❌ Error: {e}")
                stats['skipped'] += 1
                continue

        # 🔥 ФИНАЛЬНЫЙ СБРОС всех оставшихся батчей
        logger.info("⏰ Timeout reached, flushing remaining batches...")
        for key, records in batches.items():
            if records:
                source, date_str = key
                if save_batch_to_hdfs(records, source, date_str, stats['batches_saved']):
                    stats['batches_saved'] += 1
                    stats['total_saved'] += len(records)

        elapsed = time.time() - start_time
        logger.info("=" * 60)
        logger.info(f"✅ FINISHED in {elapsed:.1f}s")
        logger.info(f"📊 Total received: {stats['total_received']}")
        logger.info(f"📊 Total saved: {stats['total_saved']}")
        logger.info(f"📊 Batches saved: {stats['batches_saved']}")
        logger.info(f"📊 Skipped: {stats['skipped']}")
        if stats['total_saved'] > 0:
            logger.info(f"⚡ Speed: {stats['total_saved']/elapsed:.1f} records/sec")

    except KeyboardInterrupt:
        logger.info("\n👋 Stopped by user")
    finally:
        consumer.close()

if __name__ == "__main__":
    main()