import threading
import time
from queue import Queue, Empty
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

@dataclass
class PrintJob:
    id: int
    client_id: str
    document: str
    pages: int
    priority: int  # 1 = alta, 2 = media, 3 = baja
    status: str = "queued"
    created_at: float = field(default_factory=time.time)
    processed_at_start: Optional[float] = None
    processed_at_end: Optional[float] = None

class HistoryManager:
    def __init__(self):
        self._completed: List[PrintJob] = []
        self._lock = threading.Lock()

    def add_completed(self, job: PrintJob):
        with self._lock:
            self._completed.append(job)

    def get_history(self) -> List[PrintJob]:
        with self._lock:
            return list(self._completed)

    def size(self) -> int:
        with self._lock:
            return len(self._completed)

class JobProcessor:
    def __init__(self, concurrency: int, processing_time_sec: float, history: HistoryManager | None = None):
        self.concurrency = max(1, int(concurrency))
        self.processing_time = float(processing_time_sec)  # base por página
        self.history = history or HistoryManager()

        self._queue: "Queue[PrintJob]" = Queue()
        self._threads: list[threading.Thread] = []
        self._stop_event = threading.Event()
        self._started = False
        self._lock = threading.Lock()

    def start(self):
        with self._lock:
            if self._started:
                return
            self._stop_event.clear()
            self._threads = []
            for i in range(self.concurrency):
                t = threading.Thread(target=self._worker, args=(i+1,), daemon=True)
                t.start()
                self._threads.append(t)
            self._started = True

    def stop(self):
        with self._lock:
            if not self._started:
                return
            self._stop_event.set()
        # Unblock queue.get()
        for _ in self._threads:
            self._queue.put(None)  # type: ignore
        for t in self._threads:
            t.join(timeout=2.0)
        with self._lock:
            self._threads.clear()
            self._started = False

    def is_running(self) -> bool:
        return self._started and not self._stop_event.is_set()

    def submit(self, job: PrintJob):
        self._queue.put(job)

    def queue_size(self) -> int:
        return self._queue.qsize()

    def stats(self) -> Dict[str, Any]:
        return {
            "concurrency": self.concurrency,
            "processing_time_sec": self.processing_time,
            "history_size": self.history.size(),
            "queue_size": self.queue_size(),
            "status": "running" if self.is_running() else "stopped",
        }

    def _simulate_printing(self, job: PrintJob) -> bool:
        # tiempo total = processing_time * pages, ajustado por prioridad
        total = self.processing_time * max(1, job.pages)
        if job.priority == 1:
            total *= 0.8
        elif job.priority == 3:
            total *= 1.2

        # dormir en pequeños pasos para poder reaccionar al stop
        step = 0.1
        elapsed = 0.0
        while elapsed < total:
            if self._stop_event.is_set():
                return True  # cancelado
            time.sleep(min(step, total - elapsed))
            elapsed += step
        return False

    def _worker(self, worker_id: int):
        while not self._stop_event.is_set():
            try:
                job = self._queue.get(timeout=0.5)
            except Empty:
                continue
            if job is None:  # señal de salida
                break
            if self._stop_event.is_set():
                break

            job.status = "processing"
            job.processed_at_start = time.time()

            canceled = self._simulate_printing(job)
            job.processed_at_end = time.time()

            if canceled:
                job.status = "canceled"
            else:
                job.status = "completed"
                self.history.add_completed(job)

            self._queue.task_done()