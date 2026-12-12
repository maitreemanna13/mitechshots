"""Alerting application: reads committed alerts, notifies once per alert_id, commits after the work is done."""
import json
import os


def handle(value, store, notify):
    """store.add(key) returns True only the first time a key is added (Redis SET NX, or a unique index)."""
    alert = json.loads(value)
    if not store.add(alert["alert_id"]):
        return "duplicate"
    try:
        notify(alert)
    except Exception:
        store.remove(alert["alert_id"])                  # let the redelivery try again
        raise
    return "sent"


def main(store, notify):
    from confluent_kafka import Consumer
    consumer = Consumer({"bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"], "group.id": "alerting",
                         "isolation.level": "read_committed",        # hide alerts from aborted transactions
                         "enable.auto.commit": False, "auto.offset.reset": "earliest"})
    consumer.subscribe(["fraud.alerts.v1"])
    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                raise RuntimeError(msg.error())
            handle(msg.value(), store, notify)
            consumer.commit(message=msg, asynchronous=False)
    finally:
        consumer.close()
