"""A capacity plan for the event platform. Every input is an ASSUMPTION, named and listed, so the plan can be
recomputed when one changes."""
import math
from units import Qty

ASSUMPTIONS = {
    # name: (value, meaning, as written)
    'daily_volume': (Qty(10, 'TB/day'), 'raw event bytes per day (the module target)', '10 TB/day'),
    'event_size': (Qty(1, 'KB/ev'), 'average event size', '1 KB'),
    'peak_factor': (3, 'peak rate / average rate', '3'),
    'wire_compression': (2, 'producer compression ratio in the event log', '2'),
    'log_replication': (3, 'copies of each event-log partition', '3'),
    'log_retention': (Qty(7, 'day'), 'event-log retention', '7 days'),
    'lake_compression': (4, 'raw bytes / columnar bytes', '4'),
    'lake_retention': (Qty(2, 'year'), 'lakehouse retention', '2 years'),
    'core_rate': (Qty(20, 'MB/s*core'), 'processing rate per core (measure yours)', '20 MB/s per core'),
    'target_util': (0.7, 'highest planned utilisation', '0.7'),
    'zones': (3, 'zones; survive the loss of one', '3'),
    'consumer_groups': (3, 'independent readers of the event log', '3'),
}



def plan(over=None):
    A = {k: v[0] for k, v in ASSUMPTIONS.items()}
    A.update(over or {})
    avg_bytes = A['daily_volume']
    peak_bytes = avg_bytes * A['peak_factor']
    avg_events = avg_bytes / A['event_size']
    peak_events = avg_events * A['peak_factor']
    log_store = avg_bytes * A['log_retention'] / A['wire_compression'] * A['log_replication']
    lake_store = avg_bytes * A['lake_retention'] / A['lake_compression']
    cores_needed = peak_bytes / A['core_rate']
    cores_util = cores_needed.to('core') / A['target_util']
    cores_zone = cores_util * A['zones'] / (A['zones'] - 1)
    log_in = peak_bytes / A['wire_compression']
    log_repl = log_in * (A['log_replication'] - 1)
    log_out = log_in * A['consumer_groups']
    return {
        'average events': (avg_events.to('ev/s'), 'events/s'),
        'peak events': (peak_events.to('ev/s'), 'events/s'),
        'average ingest': (avg_bytes.to('MB/s'), 'MB/s'),
        'peak ingest': (peak_bytes.to('MB/s'), 'MB/s'),
        'event-log storage': (log_store.to('TB'), 'TB'),
        'lakehouse storage': (lake_store.to('TB'), 'TB'),
        'cores at 100% busy': (cores_needed.to('core'), 'cores'),
        'cores at target utilisation': (cores_util, 'cores'),
        'cores surviving a zone loss': (math.ceil(cores_zone), 'cores'),
        'event-log ingress at peak': (log_in.to('MB/s'), 'MB/s'),
        'replication traffic at peak': (log_repl.to('MB/s'), 'MB/s'),
        'consumer egress at peak': (log_out.to('MB/s'), 'MB/s'),
    }
