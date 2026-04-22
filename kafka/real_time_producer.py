#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Real-time Producer для Apache Kafka
Периодически опрашивает сайт ЦБ РФ и отправляет актуальный курс JPY в Kafka
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import logging
from datetime import datetime
from kafka import KafkaProducer
from kafka.errors import KafkaError

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.StreamHandler()]
)

KAFKA_BROKER = "localhost:9092"
TOPIC = "raw-data"
POLL_INTERVAL_SEC = 60  

def fetch_latest_jpy_rate():
    """Получает актуальный курс JPY с сайта ЦБ РФ"""
    url = "https://www.cbr.ru/scripts/XML_daily.asp"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        char_code = soup.find('charcode', string='JPY')
        
        if not char_code:
            logging.warning(" JPY не найден в ответе ЦБ")
            return None
        
        valute = char_code.parent
        nominal = int(valute.find('nominal').text)
        value_str = valute.find('value').text.replace(',', '.')
        rate = float(value_str) / nominal
        
        return round(rate, 6)
    except requests.exceptions.RequestException as e:
        logging.error(f" Ошибка сети: {e}")
        return None
    except Exception as e:
        logging.error(f" Ошибка парсинга: {e}")
        return None

def create_producer():
    """Создаёт Kafka Producer с автоматическим переподключением"""
    while True:
        try:
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BROKER,
                value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode('utf-8'),
                acks='all',
                retries=3,
                retry_backoff_ms=1000
            )
            logging.info(" Real-time producer подключён к Kafka")
            return producer
        except KafkaError as e:
            logging.error(f" Ошибка подключения к Kafka: {e}. Повтор через 5 сек...")
            time.sleep(5)

def main():
    producer = create_producer()
    logging.info("🚀 Запуск real-time producer (опрос ЦБ РФ)")
    
    while True:
        try:
            rate = fetch_latest_jpy_rate()
            
            if rate is not None:
                now = datetime.now()
                # Формируем сообщение в том же формате, что и batch producer
                message = {
                    "Дата (ДД/ММ/ГГГГ)": now.strftime("%d/%m/%Y"),
                    "Курс JPY к RUB": str(rate),
                    "source": "realtime",
                    "ingested_at": now.strftime("%Y-%m-%d %H:%M:%S")
                }
                
                # Отправка в Kafka
                producer.send(TOPIC, value=message)
                producer.flush()
                logging.info(f" Отправлен курс: {rate} руб./¥")
            else:
                logging.warning(" Пропуск итерации: курс не получен")
                
        except KeyboardInterrupt:
            logging.info("⏹ Остановка producer по Ctrl+C")
            break
        except Exception as e:
            logging.error(f" Критическая ошибка в цикле: {e}")
            
        time.sleep(POLL_INTERVAL_SEC)
        
    producer.close()
    logging.info(" Producer закрыт")

if __name__ == "__main__":
    main()