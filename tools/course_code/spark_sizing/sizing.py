"""Cluster sizing calculator: from data volume, a measured processing rate and an SLA to partitions, executors
and nodes, with the memory each task gets. Pure Python, no Spark needed.

Every result is arithmetic on the inputs. The processing rate is an input you must measure on your own job
(see the benchmarking chapter); the value used below is a placeholder for the example, not a benchmark.

Run:  python sizing.py
Tested with: Python 3.10.
"""
import math
from dataclasses import dataclass

MB_PER_GB = 1024
RESERVED_MB = 300


@dataclass(frozen=True)
class Node:
    cores: int = 16
    memory_gb: int = 128
    reserved_cores: int = 1          # operating system and node daemons
    reserved_memory_gb: int = 8


@dataclass(frozen=True)
class Executor:
    cores: int = 5
    heap_gb: int = 18

    @property
    def container_gb(self) -> float:
        heap_mb = self.heap_gb * MB_PER_GB
        return (heap_mb + max(384, heap_mb * 0.10)) / MB_PER_GB          # heap + default overhead

    @property
    def per_task_mb(self) -> int:
        unified = (self.heap_gb * MB_PER_GB - RESERVED_MB) * 0.6
        return int(unified / self.cores)                                  # ceiling with every core busy


@dataclass(frozen=True)
class Job:
    input_gb: float                  # compressed input read per run
    shuffle_ratio: float = 0.5       # shuffle bytes written / input bytes (read it from the Spark UI)
    rate_mb_per_core_s: float = 10.0 # PLACEHOLDER: measured input MB processed per core-second for this job
    sla_minutes: int = 60
    headroom: float = 0.7            # plan to finish in 70% of the SLA: retries, skew, busy clusters


def size(job: Job, executor: Executor = Executor(), node: Node = Node(),
         split_mb: int = 128, shuffle_partition_mb: int = 200) -> dict:
    input_mb = job.input_gb * MB_PER_GB
    core_seconds = input_mb / job.rate_mb_per_core_s
    cores = math.ceil(core_seconds / (job.sla_minutes * 60 * job.headroom))
    executors = math.ceil(cores / executor.cores)
    per_node = min((node.cores - node.reserved_cores) // executor.cores,
                   int((node.memory_gb - node.reserved_memory_gb) // executor.container_gb))
    nodes = math.ceil(executors / per_node)
    total_cores = executors * executor.cores
    scan_tasks = math.ceil(input_mb / split_mb)
    shuffle_mb = input_mb * job.shuffle_ratio
    shuffle_partitions = max(total_cores, math.ceil(shuffle_mb / shuffle_partition_mb))
    return {
        'input_gb': job.input_gb, 'core_hours': core_seconds / 3600, 'cores': total_cores,
        'executors': executors, 'executors_per_node': per_node, 'nodes': nodes,
        'scan_tasks': scan_tasks, 'scan_waves': math.ceil(scan_tasks / total_cores),
        'shuffle_gb': shuffle_mb / MB_PER_GB, 'shuffle_partitions': shuffle_partitions,
        'shuffle_mb_per_task': shuffle_mb / shuffle_partitions,
        'per_task_memory_mb': executor.per_task_mb,
        # nodes are held while the work runs: core-hours spread over the cores we have
        'node_hours': nodes * (core_seconds / 3600) / total_cores,
    }


def print_table(rows, title):
    print(title)
    head = (f"{'input':>8}{'core-h':>8}{'cores':>7}{'execs':>7}{'nodes':>7}{'scan tasks':>12}{'waves':>7}"
            f"{'shuffle GB':>12}{'shuffle parts':>15}{'MB/task':>9}{'task mem MB':>13}{'node-h':>8}")
    print(head)
    print('-' * len(head))
    for r in rows:
        print(f"{r['input_gb']:>6,.0f}GB{r['core_hours']:>8.1f}{r['cores']:>7,}{r['executors']:>7,}{r['nodes']:>7,}"
              f"{r['scan_tasks']:>12,}{r['scan_waves']:>7,}{r['shuffle_gb']:>12,.0f}{r['shuffle_partitions']:>15,}"
              f"{r['shuffle_mb_per_task']:>9,.0f}{r['per_task_memory_mb']:>13,}{r['node_hours']:>8.1f}")
    print()


def main():
    print("Executor 5 cores, 18 GB heap (container %.1f GB); node 16 cores, 128 GB; %d executors per node\n"
          % (Executor().container_gb, size(Job(100))['executors_per_node']))
    volumes = (100, 1024, 10 * 1024)
    print_table([size(Job(v)) for v in volumes],
                "1. Placeholder rate 10 MB per core-second, 60-minute SLA, plan for 70% of it")
    print_table([size(Job(v, rate_mb_per_core_s=5.0)) for v in volumes],
                "2. Same jobs if the measured rate is half (5 MB per core-second): cores and nodes double")
    print_table([size(Job(v, sla_minutes=240)) for v in volumes],
                "3. Same jobs with a 4-hour SLA: fewer cores for the same core-hours (at least one executor)")
    print_table([size(Job(v), executor=Executor(cores=8, heap_gb=18)) for v in volumes],
                "4. 8 cores per executor, same heap: less memory per task, and only 1 executor fits a 15-core node")


if __name__ == '__main__':
    main()
