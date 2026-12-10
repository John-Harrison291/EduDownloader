import hashlib
from pathlib import Path
import subprocess
import threading
import time
import unittest
from dataclasses import FrozenInstanceError
from unittest.mock import patch

from ui_qt import tasks


class QtTaskContracts(unittest.TestCase):
    def make_queue(self, **kwargs):
        queue = tasks.Tasks(**kwargs)

        def close():
            queue.begin_close()
            self.wait_until(lambda: queue.stopped)

        self.addCleanup(close)
        return queue

    def wait_until(self, predicate):
        deadline = time.monotonic() + 8
        while not predicate():
            if time.monotonic() > deadline:
                self.fail("O worker não atingiu o estado esperado.")
            time.sleep(0.003)

    def terminals(self, queue, expected):
        events = []

        def received():
            events.extend(queue.drain())
            return (
                sum(e.state in ("done", "error", "cancelled") for e in events)
                == expected
            )

        self.wait_until(received)
        return events

    def test_fifo_for_downloads_and_independent_document_lane(self):
        queue = self.make_queue()
        entered, release, document = (
            threading.Event(),
            threading.Event(),
            threading.Event(),
        )
        execution = []

        def work(event, cancel, update):
            if event.kind == "pdf":
                document.set()
            else:
                execution.append(event.id)
                entered.set()
                if not release.wait(5):
                    raise TimeoutError
            return "Amostra"

        with patch.object(tasks, "_sample_operation", work):
            first = queue.submit("download", "Amostra")
            self.assertTrue(entered.wait(3))
            second = queue.submit("download", "Amostra")
            third = queue.submit("download", "Amostra")
            independent = queue.submit("pdf", "Documento")
            self.assertTrue(document.wait(3))
            self.assertTrue(queue.cancel(second))
            self.assertFalse(queue.cancel(second))
            release.set()
            events = self.terminals(queue, 4)
        self.assertEqual(execution, [first, third])
        for job_id in (first, third, independent):
            self.assertEqual(
                [e.state for e in events if e.id == job_id],
                ["queued", "running", "done"],
            )
        self.assertEqual(
            [e.state for e in events if e.id == second], ["queued", "cancelled"]
        )
        self.assertEqual(len({first, second, third, independent}), 4)
        self.assertFalse(queue.cancel(second))
        with self.assertRaises(FrozenInstanceError):
            events[0].percent = 30

    def test_bounded_without_consumer_and_stale_generation_ignored(self):
        queue = self.make_queue(capacity=2)
        callbacks = []
        finished = threading.Event()

        def work(event, cancel, update):
            callbacks.append(update)
            for pct in range(1, 100):
                update(pct)
                update(pct - 1)
            if len(callbacks) == 2:
                finished.set()
            return "Amostra"

        with patch.object(tasks, "_sample_operation", work):
            first = queue.submit("download", "Primeiro")
            second = queue.submit("download", "Segundo")
            self.assertTrue(finished.wait(3))
            with self.assertRaisesRegex(ValueError, "cheia"):
                queue.submit("download", "Sem espaço")
            events = self.terminals(queue, 2)
            self.assertLessEqual(len(events), 8)
            for job_id in (first, second):
                self.assertEqual(
                    [(e.state, e.percent) for e in events if e.id == job_id],
                    [("queued", 0), ("running", 0), ("running", 99), ("done", 100)],
                )
            replacement = queue.submit("download", "Primeiro")
            callbacks[0](50)
            events = self.terminals(queue, 1)
        self.assertTrue(all(e.id == replacement for e in events))
        self.assertGreater(replacement, second)

    def test_close_cancels_active_and_pending_and_preserves_order(self):
        queue = self.make_queue()
        entered, release = threading.Event(), threading.Event()

        def work(event, cancel, update):
            update(12)
            entered.set()
            release.wait(5)
            update(76)
            return "resultado"

        with patch.object(tasks, "_sample_operation", work):
            active = queue.submit("download", "Ativa")
            self.assertTrue(entered.wait(3))
            pending = queue.submit("download", "Pendente")
            queue.begin_close()
            self.assertFalse(queue.stopped)
            queue.begin_close()
            with self.assertRaisesRegex(ValueError, "encerrando"):
                queue.submit("pdf", "Nova")
            release.set()
            self.wait_until(lambda: queue.stopped)
            events = queue.drain()
        self.assertEqual(
            [(e.id, e.state, e.percent) for e in events],
            [
                (active, "queued", 0),
                (active, "running", 0),
                (active, "running", 12),
                (pending, "queued", 0),
                (pending, "cancelled", 0),
                (active, "cancelled", 12),
            ],
        )
        self.assertEqual(queue.drain(), ())

    def test_coalesced_progress_follows_latest_update_across_lanes(self):
        queue = self.make_queue()
        ready = {kind: threading.Event() for kind in ("pdf", "download")}
        release = threading.Event()
        publish = {}

        def work(event, cancel, update):
            publish[event.kind] = update
            ready[event.kind].set()
            release.wait(5)
            return ""

        with patch.object(tasks, "_sample_operation", work):
            download = queue.submit("download", "Download")
            pdf = queue.submit("pdf", "PDF")
            self.assertTrue(all(gate.wait(3) for gate in ready.values()))
            for pct in range(1, 100):
                publish["pdf"](pct)
                publish["download"](pct)
            events = queue.drain()
            # Dois eventos estruturais por via mais apenas o progresso mais recente.
            self.assertEqual(len(events), 6)
            self.assertEqual(
                [(e.id, e.percent) for e in events[-2:]], [(pdf, 99), (download, 99)]
            )
            release.set()
            self.assertEqual(len(self.terminals(queue, 2)), 2)

    def test_error_is_safe_terminal_and_next_item_runs(self):
        queue = self.make_queue()

        def work(event, cancel, update):
            if event.label == "Falha":
                raise OSError("detalhe sintético da infraestrutura")
            return "Resultado"

        with patch.object(tasks, "_sample_operation", work):
            first = queue.submit("pdf", "Falha")
            second = queue.submit("pdf", "Exemplo")
            events = self.terminals(queue, 2)
        errors = [e for e in events if e.state == "error"]
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].id, first)
        self.assertNotIn("infraestrutura", errors[0].result)
        self.assertEqual(
            events[-1],
            tasks.TaskEvent(
                second, "pdf", "Exemplo", "done", 100, "Resultado", "Amostra.pdf"
            ),
        )

    def test_real_sample_and_child_are_local_and_finish(self):
        queue = self.make_queue()
        job_id = queue.submit("pdf", "Prévia", document="Caderno.pdf")
        events = self.terminals(queue, 1)
        self.assertEqual(events[-1].id, job_id)
        self.assertEqual(events[-1].state, "done")
        self.assertEqual(events[-1].document, "Caderno.pdf")
        self.assertRegex(events[-1].result, r"Amostra processada · [a-f0-9]{12}$")
        self.assertTrue(
            any(e.state == "running" and 0 < e.percent < 100 for e in events)
        )

    def test_document_bytes_and_options_change_repeatable_result(self):
        queue = self.make_queue()

        def result(label, **options):
            queue.submit("pdf", label, **options)
            terminal = self.terminals(queue, 1)[-1]
            self.assertEqual(terminal.state, "done")
            return terminal.result

        def fast_digest(algorithm, data, salt, iterations):
            return hashlib.sha256(data + salt).digest()

        # A carga integral e o filho real são exercitados no teste anterior.
        with (
            patch.object(tasks.hashlib, "pbkdf2_hmac", fast_digest),
            patch.object(tasks, "_run_child"),
        ):
            first = result("Prévia")
            self.assertEqual(first, result("Prévia", document="Amostra.pdf"))
            self.assertNotEqual(first, result("Prévia", document="Caderno.pdf"))
            self.assertNotEqual(first, result("Prévia detalhada"))
            with patch.object(
                Path, "read_bytes", return_value=b"%PDF-fixture alterada"
            ):
                self.assertNotEqual(first, result("Prévia"))

    def test_external_document_paths_rejected_before_queue_admission(self):
        queue = self.make_queue()
        for document in (
            "../Amostra.pdf",
            r"C:\externo\Caderno.pdf",
            r"sub\Amostra.pdf",
            "amostra.pdf",
            Path("Amostra.pdf"),
            None,
        ):
            with self.subTest(document=document), self.assertRaises(ValueError):
                queue.submit("pdf", "Prévia", document=document)
        self.assertEqual(queue.drain(), ())

    def test_close_reaps_real_synthetic_child_before_stopped(self):
        queue = self.make_queue()
        spawned = threading.Event()
        processes = []
        popen = subprocess.Popen

        def observe(*args, **kwargs):
            process = popen(*args, **kwargs)
            processes.append(process)
            spawned.set()
            return process

        with patch.object(tasks.subprocess, "Popen", observe):
            job_id = queue.submit("download", "Amostra")
            self.assertTrue(spawned.wait(5))
            queue.begin_close()
            self.wait_until(lambda: queue.stopped)
        self.assertEqual(len(processes), 1)
        self.assertIsNotNone(processes[0].poll())
        self.assertEqual(queue.drain()[-1].state, "cancelled")
        self.assertFalse(queue.cancel(job_id))

    def test_validation_and_close_before_use(self):
        queue = self.make_queue()
        for kind, label in (
            ("media", "Teste"),
            ("pdf", ""),
            ("pdf", "a" * 161),
            ("pdf", "um\ndois"),
            ("download", None),
        ):
            with self.subTest(kind=kind, label=label), self.assertRaises(ValueError):
                queue.submit(kind, label)
        self.assertFalse(queue.cancel(True))
        self.assertEqual(queue.drain(), ())
        queue.begin_close()
        self.assertTrue(queue.stopped)

    def test_wait_closed_cancels_both_lanes_and_waiting_job_before_return(self):
        queue = self.make_queue()
        started = {kind: threading.Event() for kind in ("download", "pdf")}

        def work(event, cancelled, progress):
            started[event.kind].set()
            if not cancelled.wait(5):
                raise TimeoutError
            return ""

        with patch.object(tasks, "_sample_operation", work):
            active = queue.submit("download", "Ativa")
            pdf = queue.submit("pdf", "Documento")
            self.assertTrue(all(gate.wait(3) for gate in started.values()))
            pending = queue.submit("download", "Em espera")
            queue.wait_closed()
            self.assertTrue(queue.stopped)
            self.assertCountEqual(
                [e.id for e in queue.drain() if e.state == "cancelled"],
                [active, pdf, pending],
            )
            queue.wait_closed()
            self.assertEqual(queue.drain(), ())
