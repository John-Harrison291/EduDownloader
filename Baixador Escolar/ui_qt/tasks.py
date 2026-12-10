"""Fila da demonstração. Todas as operações trabalham apenas com dados sintéticos."""

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, replace
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Condition, Event, Thread
from time import monotonic


DOCUMENTS = ("Amostra.pdf", "Caderno.pdf")


@dataclass(frozen=True, slots=True)
class TaskEvent:
    id: int
    kind: str
    label: str
    state: str
    percent: int = 0
    result: str = ""
    document: str = ""


@dataclass(slots=True)
class _Job:
    snapshot: TaskEvent
    cancelled: Event


def _run_child(cancelled: Event) -> None:
    # O subprocesso de teste não recebe rótulos, URLs, caminhos ou comandos da UI.
    command = [
        sys.executable,
        "-I",
        "-S",
        "-c",
        "import hashlib; hashlib.pbkdf2_hmac('sha256', b'fixture', b'edu', 300000)",
    ]
    with subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as child:
        deadline = monotonic() + 10
        try:
            while child.poll() is None:
                if cancelled.wait(0.025):
                    return
                if monotonic() >= deadline:
                    raise TimeoutError
            if child.returncode:
                raise RuntimeError
        finally:
            if child.poll() is None:
                child.kill()
            child.wait()


def _sample_operation(
    task: TaskEvent, cancelled: Event, progress: Callable[[int], None]
) -> str:
    """Cálculo, I/O temporário e um filho fixo no worker, sem acesso ao produto."""
    seed = hashlib.sha256(task.kind.encode("ascii"))
    if task.kind == "pdf":
        fixture = Path(__file__).with_name("samples") / task.document
        if (
            fixture.is_symlink()
            or fixture.is_junction()
            or fixture.parent.is_symlink()
            or fixture.parent.is_junction()
        ):
            raise ValueError("Amostra indisponível.")
        seed.update(fixture.read_bytes())
        seed.update(task.label.encode("utf-8"))
    digest = seed.digest()
    with tempfile.TemporaryFile(prefix="edu-qt-sample-") as sample:
        for percent in range(1, 101):
            if cancelled.is_set():
                return ""
            if percent == 20:
                _run_child(cancelled)
            # Trabalho suficiente para exercitar progresso sem simular uma carga de benchmark.
            digest = hashlib.pbkdf2_hmac("sha256", digest, b"EduDownloader", 8000)
            sample.write(digest)
            progress(min(percent, 99))
        sample.seek(0)
        checksum = hashlib.file_digest(sample, "sha256").hexdigest()
    return f"Amostra processada · {checksum[:12]}"


class Tasks:
    """Uma via FIFO de downloads e outra de documentos, com IDs nunca reutilizados.

    Cada admissão reserva capacidade até a leitura do terminal. Cada ID ocupa até
    quatro eventos (entrada, início, último progresso, terminal). Assim o produtor
    pode concluir mesmo que a interface deixe de consumir temporariamente.
    """

    def __init__(self, *, capacity: int = 32) -> None:
        if type(capacity) is not int or not 1 <= capacity <= 100:
            raise ValueError("O limite deve estar entre 1 e 100 tarefas.")
        self._capacity = capacity
        self._control = Condition()
        self._jobs: dict[int, _Job] = {}
        self._events: dict[tuple[int, str], TaskEvent] = {}
        self._waiting: dict[str, deque[int]] = {"download": deque(), "pdf": deque()}
        self._workers: dict[str, Thread] = {}
        self._last_id = 0
        self._closing = False

    def submit(self, kind: str, label: str, *, document: str = DOCUMENTS[0]) -> int:
        if not isinstance(kind, str) or kind not in self._waiting:
            raise ValueError("Tipo de tarefa desconhecido.")
        if not isinstance(label, str) or not label.isprintable() or not label.strip():
            raise ValueError("Informe um nome para a amostra.")
        if len(label) > 160:
            raise ValueError("Use um nome de até 160 caracteres.")
        if type(document) is not str or document not in DOCUMENTS:
            raise ValueError("Escolha um dos documentos de exemplo.")
        with self._control:
            if self._closing:
                raise ValueError("A demonstração está encerrando.")
            if len(self._jobs) >= self._capacity:
                raise ValueError(
                    "A fila está cheia. Aguarde a conclusão de uma tarefa."
                )
            if kind not in self._workers:
                worker = Thread(
                    target=self._run, args=(kind,), name=f"qt-sample-{kind}"
                )
                try:
                    worker.start()
                except RuntimeError:
                    raise ValueError("Não foi possível iniciar a tarefa.") from None
                self._workers[kind] = worker
            self._last_id += 1
            task = TaskEvent(
                self._last_id,
                kind,
                label.strip(),
                "queued",
                document=document if kind == "pdf" else "",
            )
            self._jobs[task.id] = _Job(task, Event())
            self._waiting[kind].append(task.id)
            self._events[task.id, "queued"] = task
            self._control.notify_all()
            return task.id

    def _publish(self, job: _Job, state: str, percent: int, result: str = "") -> None:
        task = replace(job.snapshot, state=state, percent=percent, result=result)
        job.snapshot = task
        key = task.id, "progress" if state == "running" and percent else state
        # Reinsira o último progresso na posição cronológica correta entre as vias.
        self._events.pop(key, None)
        self._events[key] = task

    def _progress(self, job: _Job, percent: int) -> None:
        with self._control:
            if (
                job.snapshot.state == "running"
                and not job.cancelled.is_set()
                and job.snapshot.percent < percent < 100
            ):
                self._publish(job, "running", percent)

    def _run(self, kind: str) -> None:
        waiting = self._waiting[kind]
        while True:
            with self._control:
                self._control.wait_for(lambda: self._closing or waiting)
                if self._closing:
                    return
                job = self._jobs[waiting.popleft()]
                self._publish(job, "running", 0)
            try:
                result = _sample_operation(
                    job.snapshot,
                    job.cancelled,
                    lambda p, current=job: self._progress(current, p),
                )
                state = "done"
            except Exception:
                state, result = "error", "Não foi possível processar a amostra."
            with self._control:
                if job.cancelled.is_set():
                    state, result = "cancelled", ""
                self._publish(
                    job, state, 100 if state == "done" else job.snapshot.percent, result
                )

    def _cancel(self, job: _Job) -> bool:
        task = job.snapshot
        if task.state not in ("queued", "running") or job.cancelled.is_set():
            return False
        job.cancelled.set()
        if task.state == "queued":
            self._waiting[task.kind].remove(task.id)
            self._publish(job, "cancelled", 0)
        return True

    def cancel(self, job_id: int) -> bool:
        with self._control:
            job = self._jobs.get(job_id) if type(job_id) is int else None
            return self._cancel(job) if job is not None else False

    def drain(self) -> tuple[TaskEvent, ...]:
        """Coleta na thread gráfica. Havendo contenção, o próximo tick retoma."""
        if not self._control.acquire(blocking=False):
            return ()
        try:
            events = tuple(self._events.values())
            self._events.clear()
            for event in events:
                if event.state in ("cancelled", "done", "error"):
                    del self._jobs[event.id]
            return events
        finally:
            self._control.release()

    def begin_close(self) -> None:
        with self._control:
            self._closing = True
            for job in self._jobs.values():
                self._cancel(job)
            self._control.notify_all()

    def wait_closed(self) -> None:
        """Cancela e aguarda os workers no finally do executor, após o loop Qt."""
        self.begin_close()
        with self._control:
            workers = tuple(self._workers.values())
        for worker in workers:
            worker.join()

    @property
    def stopped(self) -> bool:
        with self._control:
            return self._closing and all(
                not w.is_alive() for w in self._workers.values()
            )
