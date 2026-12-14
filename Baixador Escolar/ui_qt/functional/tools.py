"""Coordenação das conversões. A fila recebe snapshots e mantém a interface responsiva."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event, Lock

from PySide6.QtCore import QTimer

from ..appearance import windows_allows_motion
from .profile import load_profile, update_profile
from .tools_config import TOOLS
from .tools_page import ToolPage
from .tools_widgets import ToolCatalog


def _load_services(profile):
    from .tools_service import ToolServices

    return ToolServices(profile)


def _office_status(profile, cancel):
    from .internal_services import office_check
    from documents_component import OFFICE_IMAGE_MESSAGES

    check = office_check(profile, cancel, identify_only=True)
    if check.diagnostic_code in OFFICE_IMAGE_MESSAGES:
        return OFFICE_IMAGE_MESSAGES[check.diagnostic_code]
    return (
        "LibreOffice identificado. A integridade é verificada a cada conversão."
        if check.component
        else "Configure o LibreOffice para os demais formatos. A conversão de TXT está disponível."
    )


@dataclass
class Operation:
    job: object
    future: object
    phase: str = "prepare"
    cancel: Event = field(default_factory=Event)
    plan: object = None
    progress: object = None
    announced_phase: str = ""
    lock: Lock = field(default_factory=Lock)

    def update_progress(self, value):
        with self.lock:
            self.progress = value

    def take_progress(self):
        with self.lock:
            value, self.progress = self.progress, None
            return value


class ToolsWorkspace:
    def __init__(self, appearance, profile, navigate, back):
        self.profile = Path(profile)
        self.closing = False
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="qt-materiais")
        self.preferences = {}
        self.pending_settings = {}
        self.preference_write = None
        self.operations = {}
        self.requests = set()
        self.pending_previews = set()
        self.pending_analysis = set()
        self.openings = {}
        self.office = None
        self.stop_office = Event()
        self.boot = None
        self.loading_preferences = None
        self.preferences_ready = False
        self.services = None
        self.failure = ""
        self.pages = {
            route: ToolPage(self, route, appearance, back, navigate) for route in TOOLS
        }
        self.catalog = ToolCatalog(appearance, navigate)
        self.timer = QTimer(self.catalog, interval=60)
        self.timer.timeout.connect(self.poll)
        self.cleanup = None
        self.on_complete = None
        self.motion = windows_allows_motion()

    @property
    def busy(self):
        return bool(self.operations)

    def activate(self):
        if self.closing or self.failure:
            return
        if not self.preferences_ready and self.loading_preferences is None:
            self.loading_preferences = self.pool.submit(load_profile, self.profile)
        if not self.timer.isActive():
            self.timer.start()

    def set_motion(self, enabled):
        self.motion = enabled and windows_allows_motion()
        for route, op in self.operations.items():
            page = self.pages[route]
            if op.phase != "confirm" and page.progress.maximum() == 0:
                page.progress.setVisible(self.motion)

    def remember(self, group, key, value):
        if self.closing:
            return
        self.preferences.setdefault(group, {})[key] = value
        self.pending_settings.setdefault(group, {})[key] = value
        self.activate()

    def check_office(self, page):
        if self.closing or self.office or self.failure:
            return
        page.capacity.setText("Verificando o conversor local…")
        self.office = self.pool.submit(_office_status, self.profile, self.stop_office)
        self.activate()

    def stop_preview(self, route):
        self.requests.discard(route)
        self.pending_previews.discard(route)
        self.pending_analysis.discard(route)
        if self.services:
            self.services.invalidate(route)

    def preview(self, page):
        route = page.route
        if self.closing:
            return
        self.stop_preview(route)
        if page.paths:
            if route != "documents_pdf" and page.isVisible():
                self.interrupt_office_preview()
            if self.failure:
                page.clear_preview(self.failure)
                return
            self.requests.add(route)
            self.activate()

    def interrupt_office_preview(self):
        route = "documents_pdf"
        if route not in self.pending_previews and route not in self.requests:
            return
        page = self.pages[route]
        if not page.paths or page.paths[0].suffix.casefold() not in (".docx", ".odt"):
            return
        self.requests.discard(route)
        self.pending_previews.discard(route)
        if self.services:
            self.services.invalidate(route)
        page.clear_preview(page.document_text or "Prévia interrompida.")

    def start(self, page, job):
        if self.closing or page.busy:
            return
        if self.failure:
            page.notify("erro", self.failure)
            return
        page.clear_result()
        page.set_busy(True)
        page.notify("primaria", "Verificando arquivos e destino…")
        self.operations[page.route] = Operation(job, None)
        self.activate()

    def proceed(self, page):
        op = self.operations.get(page.route)
        if not op or op.phase != "confirm" or self.closing:
            return
        if any(
            other.phase == "run"
            and not set(op.plan.outputs).isdisjoint(other.plan.outputs)
            for other in self.operations.values()
        ):
            self.finish(page, "atencao", "Outra operação está usando o mesmo destino.")
            return
        if page.route == "documents_pdf":
            self.interrupt_office_preview()
        page.authorize.hide()
        page.progress.setVisible(self.motion)
        page.notify("primaria", "Processando o material…")
        op.phase = "run"
        op.future = self.pool.submit(
            self.services.run, op.job, op.plan, op.cancel, op.update_progress
        )
        self.timer.start()

    def cancel(self, page):
        op = self.operations.get(page.route)
        if op is None:
            return
        op.cancel.set()
        if op.phase == "confirm" or op.future is None or op.future.cancel():
            self.finish(page, "atencao", "Operação cancelada.")
        else:
            page.cancel.setEnabled(False)
            page.notify("atencao", "Cancelando a operação…")

    def finish(self, page, level, message):
        self.operations.pop(page.route, None)
        page.set_busy(False)
        page.notify(level, message)
        if page.isVisible() and page.window().isActiveWindow():
            page.run_button.setFocus()

    def open(self, page, folder):
        if not page.result or page.route in self.openings or self.closing:
            return
        from .tools_service import open_result

        self.openings[page.route] = self.pool.submit(open_result, page.result, folder)
        self.activate()

    def poll(self):
        if self.closing:
            return
        if self.loading_preferences and self.loading_preferences.done():
            try:
                prefs = self.loading_preferences.result()
                for group, changes in self.pending_settings.items():
                    prefs.setdefault(group, {}).update(changes)
                self.preferences = prefs
                self.preferences_ready = True
                for page in self.pages.values():
                    if page.built:
                        page.apply_preferences(self.preferences)
                        page.set_preparing("")
                self.boot = self.pool.submit(_load_services, self.profile)
            except Exception:
                self.failure = "Não foi possível preparar as ferramentas. Confira a pasta de preferências e reabra o EduDownloader."
            self.loading_preferences = None
        if self.boot and self.boot.done():
            try:
                self.services = self.boot.result()
            except Exception:
                self.failure = "Não foi possível iniciar os recursos de conversão. Reabra o EduDownloader."
            self.boot = None
        if self.office and self.office.done():
            try:
                status = self.office.result()
            except Exception:
                status = "A verificação do conversor está indisponível."
            self.pages["documents_pdf"].capacity.setText(status)
            self.office = None
        if self.failure:
            if self.office:
                self.stop_office.set()
                self.pages["documents_pdf"].capacity.clear()
            for route in tuple(self.requests):
                self.pages[route].clear_preview(self.failure)
            self.requests.clear()
            for route in tuple(self.operations):
                self.finish(self.pages[route], "erro", self.failure)
            for page in self.pages.values():
                if page.built:
                    page.set_preparing(self.failure)
            self.timer.stop()
            return
        if not self.services:
            return
        self._poll_settings()
        self._poll_previews()
        self._poll_operations()
        for route, future in tuple(self.openings.items()):
            if future.done():
                del self.openings[route]
                if future.exception():
                    self.pages[route].notify(
                        "erro", "O resultado está indisponível ou foi alterado."
                    )
        if not (
            self.requests
            or self.pending_previews
            or self.pending_analysis
            or self.preference_write
            or self.openings
            or self.office
            or any(op.phase != "confirm" for op in self.operations.values())
        ):
            self.timer.stop()

    def _poll_settings(self):
        if self.preference_write and self.preference_write.done():
            if self.preference_write.exception():
                for page in self.pages.values():
                    if page.isVisible():
                        page.notify(
                            "atencao", "Não foi possível gravar as preferências."
                        )
            self.preference_write = None
        if self.pending_settings and self.preference_write is None:
            changes, self.pending_settings = self.pending_settings, {}
            self.preference_write = self.pool.submit(
                update_profile, self.profile, changes
            )

    def _poll_previews(self):
        from .tools_service import quality_report

        for route in tuple(self.requests):
            page = self.pages[route]
            self.services.preview(
                route,
                page.generation,
                tuple(page.paths),
                tuple(page.rotations),
                page.options(),
                page.preview_index,
                page.render_bounds(),
            )
            self.pending_previews.add(route)
            if route in ("images_pdf", "merge"):
                self.pending_analysis.add(route)
        self.requests.clear()
        if "documents_pdf" in self.pending_previews:
            text = self.services.take_document_text()
            if text:
                self.pages["documents_pdf"].show_document_text(text)
        for pending, reader in (
            (self.pending_previews, self.services.previews),
            (self.pending_analysis, self.services.analysis),
        ):
            for route in tuple(pending):
                reply = reader.take(route)
                if reply:
                    pending.discard(route)
                    generation, bundle = reply
                    page = self.pages[route]
                    if generation == page.generation:
                        if reader is self.services.previews:
                            page.display_preview(bundle)
                        elif route == "merge":
                            if isinstance(bundle, tuple):
                                page.show_merge_details(bundle)
                        else:
                            page.analysis_info.setText(
                                quality_report(bundle, page.list.currentRow())
                                if hasattr(bundle, "qualities")
                                else "A avaliação de impressão está indisponível."
                            )

    def _poll_operations(self):
        from .tools_service import Cancelled, ToolError

        for route, op in tuple(self.operations.items()):
            page = self.pages[route]
            if op.phase == "confirm":
                continue
            if op.future is None:
                op.future = self.pool.submit(self.services.plan, op.job)
            self._show_progress(page, op)
            if not op.future.done():
                continue
            try:
                value = op.future.result()
            except Cancelled as error:
                self.finish(page, "atencao", str(error))
                continue
            except ToolError as error:
                self.finish(page, "erro", str(error))
                if (
                    page.route in ("extract", "pdf_images")
                    and page.isVisible()
                    and page.expression.isEnabled()
                ):
                    page.expression.setFocus()
                continue
            except Exception:
                self.finish(
                    page,
                    "erro",
                    "Não foi possível concluir. Confira a origem e a pasta de destino.",
                )
                continue
            if op.phase == "prepare":
                if op.cancel.is_set():
                    self.finish(page, "atencao", "Operação cancelada.")
                    continue
                op.plan, op.phase = value, "confirm"
                if value.large or value.existing:
                    lines = []
                    if value.large:
                        lines.append(
                            f"O painel ocupará {value.sheets} folhas. Confirme antes de criar."
                            if route == "poster"
                            else f"A exportação criará {len(value.outputs)} imagens."
                        )
                    if value.existing:
                        names = ", ".join(path.name for path, _ in value.existing[:4])
                        lines.append(
                            f"Substituir {len(value.existing)} arquivo(s) existente(s)? {names}"
                            + ("…" if len(value.existing) > 4 else "")
                        )
                    page.notify("atencao", "\n".join(lines))
                    page.progress.hide()
                    page.authorize.show()
                else:
                    self.proceed(page)
            else:
                if not value.outputs:
                    self.finish(page, "primaria", value.message)
                    continue
                page.result = value
                single = len(value.outputs) == 1
                page.open_file.setVisible(single)
                page.open_folder.setText(
                    "Mostrar na pasta" if single else "Abrir pasta das imagens"
                )
                page.open_folder.show()
                self.finish(page, "sucesso", value.message)
                if self.on_complete and not self.closing:
                    self.on_complete(route, value.message)

    @staticmethod
    def _show_progress(page, op):
        item = op.take_progress()
        if item is None:
            return
        if hasattr(item, "fraction"):
            done, total = item.processed_seconds, item.total_seconds
        elif hasattr(item, "completed_items"):
            done, total = item.completed_items, item.total_items
        else:
            done, total = item.completed_pages, item.total_pages
        phase = getattr(item, "phase", None)
        if page.route == "pdf_word" and phase and done == total:
            page.progress.setRange(0, 0)
            page.progress.setVisible(page.workspace.motion)
        elif page.route == "pdf_word" and total:
            page.progress.setRange(0, total)
            page.progress.setValue(done)
            page.progress.show()
        elif total:
            page.progress.show()
            page.progress.setRange(0, 100)
            page.progress.setValue(min(100, round(done * 100 / total)))
        if phase and not op.cancel.is_set():
            if page.route == "pdf_word":
                if op.announced_phase != phase:
                    page.notify("primaria", phase)
                    op.announced_phase = phase
            else:
                page.status.set_message("primaria", phase)

    def begin_close(self):
        if self.closing:
            return
        self.closing = True
        self.stop_office.set()
        self.timer.stop()
        for page in self.pages.values():
            if page.picker:
                page.picker.reject()
        for op in self.operations.values():
            op.cancel.set()
            if op.future:
                op.future.cancel()
        if self.services:
            self.services.close()
        if self.loading_preferences:
            self.loading_preferences.cancel()
        if self.boot:
            self.boot.cancel()
        self.cleanup = self.pool.submit(self._close_backends)
        self.pool.shutdown(wait=False)

    def _close_backends(self):
        services = self.services
        if self.boot and not self.boot.cancelled():
            try:
                services = self.boot.result()
            except Exception:
                pass
        if services:
            services.wait()
        if self.preference_write:
            try:
                self.preference_write.result()
            except Exception:
                pass
        if self.pending_settings:
            update_profile(self.profile, self.pending_settings)

    @property
    def stopped(self):
        return bool(
            self.cleanup
            and self.cleanup.done()
            and (not self.loading_preferences or self.loading_preferences.done())
            and all(
                not op.future or op.future.done() for op in self.operations.values()
            )
            and all(future.done() for future in self.openings.values())
            and (not self.office or self.office.done())
        )

    def wait_closed(self):
        self.begin_close()
        self.pool.shutdown(wait=True)
