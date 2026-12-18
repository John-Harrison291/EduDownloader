"""Coordenação persistente das quatro páginas internas da candidata Qt."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from pathlib import Path
from threading import Event, Lock

from PySide6.QtCore import QObject, QSettings, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog
from ..appearance import SCALES, THEMES, windows_allows_motion

from .internal_pages import AboutPage, ComponentsPage, DiagnosticsPage, PreferencesPage
from .internal_services import (
    ComponentId,
    ComponentOrigin,
    ComponentState,
    Maintenance,
    OFFICE_IMAGE_MESSAGES,
    ORIGINS,
    PURPOSE,
    STATES,
    get_downloads_dir,
    license_text,
    open_notices,
    probe_directory,
    safe_version,
)
from .profile import (
    load_profile,
    profile_settings_path,
    settings_readable,
    update_profile,
)
from .session import VIDEO, check_profile_path
from .widgets import confirm


def read_appearance(store):
    valid = {}
    for key, values in (
        ("theme", THEMES),
        ("scale", tuple(f"{scale}%" for scale in SCALES)),
    ):
        value = store.value(key)
        if isinstance(value, str) and value in values:
            valid[key] = value
    for key in ("motion", "notices"):
        value = str(store.value(key)).casefold()
        if value in ("true", "false", "1", "0"):
            valid[key] = value in ("true", "1")
    return valid if store.status() == QSettings.Status.NoError else {}


def _read_preferences(profile, isolated_ini):
    previous = profile_settings_path(profile).is_file()
    prefs = load_profile(profile)
    folder = prefs.get("dialog_folders", {}).get("downloads.output")
    available = folder and probe_directory(folder)["status"] == "ready"
    qt = read_appearance(_qt_store(profile)) if isolated_ini else {}
    return previous, prefs, folder if available else None, qt


def _qt_store(profile):
    path = profile_settings_path(profile).with_name("JanelaQt.ini")
    check_profile_path(path)
    return QSettings(str(path), QSettings.Format.IniFormat)


def _write_preferences(profile, changes):
    appearance = changes.pop("appearance", {})
    if changes:
        update_profile(profile, changes)
    if appearance:
        store = _qt_store(profile)
        for key, value in appearance.items():
            store.setValue(key, value)
        store.sync()
        if store.status() != QSettings.Status.NoError:
            raise OSError("Preferências de aparência indisponíveis.")


class InternalWorkspace(QObject):
    def __init__(self, appearance, profile, settings, navigate, back, *, store=None):
        super().__init__()
        self.profile = Path(profile)
        self.settings = settings
        self.store = store
        self.downloads = None
        self.current = None
        self.preferences_error = False
        self._dirty = set()
        self._applying = False
        self._closing = False
        self._io = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="preferencias-qt"
        )
        self._worker = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="manutencao-qt"
        )
        self._reads = []
        self._writes = {}
        self._save_future = None
        self._maintenance_job = None
        self._last_progress = None
        self._lock = Lock()
        self._cancel = Event()
        self._launch = Event()
        self._phase = ""
        self._target = None
        self._install_folder = None
        self._opened = False
        self._component_names = {}
        self._offers = {}
        self._stop_future = None
        self._picker = None
        self._activity = None
        self.services = Maintenance(self.profile, self._cancel)
        self.prefs = getattr(settings, "page", None) or PreferencesPage(
            appearance, navigate
        )
        self.components = ComponentsPage(appearance, back)
        self.diagnostics = DiagnosticsPage(appearance, back)
        self.about = AboutPage(appearance, back)
        self.pages = {
            "settings": self.prefs,
            "components": self.components,
            "diagnostics": self.diagnostics,
            "about": self.about,
        }
        self.timer = QTimer(self, interval=40)
        self.timer.timeout.connect(self._poll)
        self._wire_preferences()
        c = self.components
        c.refresh.clicked.connect(
            lambda: self._operation(c, self.services.refresh, self._display)
        )
        c.firstVisit.connect(c.refresh.click)
        for key, btn in c.queries.items():
            btn.clicked.connect(lambda checked=False, k=key: self._query(k))
            c.updates[key].clicked.connect(lambda checked=False, k=key: self._update(k))
        c.cancel.clicked.connect(self._cancel_job)
        c.repair.clicked.connect(self._repair)
        c.select.clicked.connect(self._choose_office)
        c.install.clicked.connect(self._install)
        c.choose_install_folder.clicked.connect(self._choose_install_folder)
        c.launch.clicked.connect(self._open_installer)
        c.copy.clicked.connect(self._copy_target)
        c.verify.clicked.connect(self._verify)
        self.diagnostics.run.clicked.connect(
            lambda: self._operation(
                self.diagnostics, self.services.diagnose, self._show_diagnostics
            )
        )
        self.about.read.clicked.connect(self._license)
        self.about.open_folder.clicked.connect(
            lambda: self._read(
                open_notices,
                lambda _: self.about.message("Pasta de licenças aberta."),
                self.about,
            )
        )
        self.about.licenses.currentTextChanged.connect(
            lambda _: self.about.viewer.hide()
        )
        self._draw_items(self.services.manager.list_components())
        self._request_preferences()
        self.prefs.folder.setText(str(get_downloads_dir(self.profile)))

    def _request_preferences(self):
        if self.downloads:
            self.downloads.retry_preferences.setEnabled(False)
        self._read(
            partial(_read_preferences, self.profile, self.store is None),
            self._loaded,
            self.prefs,
        )

    def _wire_preferences(self):
        p, s = self.prefs, self.settings
        if p is not getattr(s, "page", None):
            p.theme.setCurrentText(s.theme.currentText())
            p.scale.setCurrentText(s.text_scale.currentText())
            p.reduced.setChecked(not s.animations.isChecked())
            p.notices.setChecked(s.notifications.isChecked())
            p.theme.currentTextChanged.connect(s.theme.setCurrentText)
            p.scale.currentTextChanged.connect(s.text_scale.setCurrentText)
            p.reduced.toggled.connect(lambda value: s.animations.setChecked(not value))
            p.notices.toggled.connect(s.notifications.setChecked)
            s.theme.currentTextChanged.connect(p.theme.setCurrentText)
            s.text_scale.currentTextChanged.connect(p.scale.setCurrentText)
            s.animations.toggled.connect(lambda value: p.reduced.setChecked(not value))
            s.notifications.toggled.connect(p.notices.setChecked)
        s.animations.toggled.connect(self._motion_changed)
        s.theme.currentTextChanged.connect(
            lambda value: self._appearance_changed("theme", value)
        )
        s.text_scale.currentTextChanged.connect(
            lambda value: self._appearance_changed("scale", value)
        )
        s.animations.toggled.connect(
            lambda value: self._appearance_changed("motion", value)
        )
        s.notifications.toggled.connect(
            lambda value: self._appearance_changed("notices", value)
        )
        p.restore.clicked.connect(self._restore)
        p.choose.clicked.connect(self._choose_downloads)

    def _motion_changed(self, enabled):
        if self._activity and self._activity.progress.maximum() == 0:
            self._activity.progress.setVisible(enabled and windows_allows_motion())

    def _appearance_changed(self, key, value):
        if self._applying or self._closing:
            return
        self._dirty.add(key)
        changes = {}
        if self.store is None:
            changes["appearance"] = {key: value}
        else:
            self.store.setValue(key, value)
        if key == "theme" and value != "Sistema":
            changes["tema"] = value.lower()
        if key == "scale" and int(value[:-1]) in (90, 100, 110, 120):
            changes["text_scale"] = int(value[:-1])
        self._save(changes)

    def _restore(self):
        self.prefs.theme.setCurrentText("Sistema")
        self.prefs.scale.setCurrentText("100%")
        self.prefs.reduced.setChecked(False)
        self.prefs.message("Aparência restaurada.")

    def bind_downloads(self, page):
        self.downloads = page
        page.reload_preferences.connect(self._request_preferences)
        page.video.toggled.connect(
            lambda value: self._download_change(
                "ultimo_tipo", page.video.text() if value else page.audio.text()
            )
        )
        page.quality.currentTextChanged.connect(
            lambda value: (
                self._download_change("ultima_qualidade", value)
                if page.video.isChecked()
                else None
            )
        )
        page.path.textChanged.connect(self._new_destination)
        if self.current:
            self._load_downloads()
        elif self.preferences_error:
            self._preferences_failed()

    def _preferences_failed(self):
        self.preferences_error = True
        text = "Não foi possível ler as preferências de download. Confira o perfil e tente novamente."
        self.prefs.message(text)
        if self.downloads:
            self.downloads.preferences_ready = False
            self.downloads.feedback.setText(text)
            self.downloads.retry_preferences.show()
            self.downloads.retry_preferences.setEnabled(True)
            self.downloads.refresh()

    def _loaded(self, result):
        previous, prefs, destination, qt = result
        if self.store is not None:
            qt = read_appearance(self.store)
        if not settings_readable(prefs):
            self._preferences_failed()
            return
        self.preferences_error = False
        self.current = prefs, destination
        self._applying = True
        try:
            for key, widget, value in (
                ("theme", self.settings.theme, prefs["tema"].capitalize()),
                ("scale", self.settings.text_scale, f"{prefs['text_scale']}%"),
            ):
                if key in self._dirty:
                    continue
                if key in qt:
                    widget.setCurrentText(qt[key])
                elif previous:
                    widget.setCurrentText(value)
            for key, widget in (
                ("motion", self.settings.animations),
                ("notices", self.settings.notifications),
            ):
                if key in qt and key not in self._dirty:
                    widget.setChecked(qt[key])
        finally:
            self._applying = False
        if self.downloads:
            self._load_downloads()

    def _load_downloads(self):
        page = self.downloads
        prefs, destination = self.current
        self._applying = True
        try:
            if "ultimo_tipo" not in self._dirty:
                (
                    page.video if prefs["ultimo_tipo"] == VIDEO else page.audio
                ).setChecked(True)
            if "ultima_qualidade" not in self._dirty:
                page.video_quality = prefs["ultima_qualidade"]
                if page.video.isChecked():
                    page.quality.setCurrentText(page.video_quality)
            if destination and "destination" not in self._dirty:
                page.set_destination(destination)
            elif (
                "destination" not in self._dirty
                and prefs.get("dialog_folders", {}).get("downloads.output")
                and not destination
            ):
                self.prefs.message(
                    "A pasta salva está indisponível. Escolha outra pasta para os downloads."
                )
                page.destination_required = True
                page.feedback.setText(
                    "A pasta salva está indisponível. Escolha outra pasta de destino."
                )
            page.preferences_ready = True
            if not page.retry_preferences.isHidden():
                page.retry_preferences.hide()
                if not page.destination_required:
                    page.feedback.setText("Preferências de download carregadas.")
            page.refresh()
        finally:
            self._applying = False

    def _download_change(self, key, value):
        if not self._applying:
            self._dirty.add(key)
            self._save({key: value})

    def _new_destination(self, value):
        if not self.downloads.destination:
            return
        self.prefs.folder.setText(value)
        self.downloads.refresh()
        if not self._applying:
            self._dirty.add("destination")
            self._save({"dialog_folders": {"downloads.output": value}})

    def _choose_downloads(self):
        self._directory(
            self.prefs, "Escolher pasta de downloads", self._accept_destination
        )

    def _accept_destination(self, path):
        def inspect():
            return probe_directory(path, write=True)["status"] == "ready"

        def display(available):
            if available and self.downloads:
                self.downloads.set_destination(path)
                self.prefs.message("Pasta de downloads alterada.")
            else:
                self.prefs.message("Não foi possível gravar na pasta escolhida.")

        self._read(inspect, display, self.prefs)

    def _directory(self, parent, title, chosen):
        if self._picker is not None:
            self._picker.raise_()
            return
        dlg = QFileDialog(parent, title, str(get_downloads_dir(self.profile)))
        self._picker = dlg
        dlg.setOption(QFileDialog.Option.DontUseNativeDialog)
        dlg.setFileMode(QFileDialog.FileMode.Directory)
        dlg.setOption(QFileDialog.Option.ShowDirsOnly)
        dlg.fileSelected.connect(chosen)

        def finished():
            self._picker = None
            dlg.deleteLater()

        dlg.finished.connect(finished)
        dlg.open()

    def set_logo(self, icon):
        self.about.set_logo(icon)

    @property
    def busy(self):
        return self._maintenance_job is not None or self.services.has_pending_installer

    def _read(self, fn, show, page):
        if not self._closing:
            self._reads.append((self._io.submit(fn), show, page))
            self.timer.start()

    def _save(self, changes):
        if not self._closing:
            if "appearance" in changes:
                changes["appearance"] = {
                    **self._writes.get("appearance", {}),
                    **changes["appearance"],
                }
            self._writes.update(changes)
            self._flush()
            self.timer.start()

    def _flush(self):
        if self._writes and self._save_future is None:
            changes, self._writes = self._writes, {}
            self._save_future = self._io.submit(
                _write_preferences, self.profile, changes
            )

    def _draw_items(self, snapshots):
        for item in snapshots:
            key = item.component_id
            version = safe_version(item.version)
            kind = {
                ComponentState.READY: "sucesso",
                ComponentState.NOT_CHECKED: "primaria",
                ComponentState.MISSING: "atencao",
                ComponentState.NOT_CONFIGURED: "atencao",
            }.get(item.state, "erro")
            self.components.rows[key].set_message(
                kind, STATES[item.state] + (f" · {version}" if version else "")
            )
            description = f"{item.display_name} · {ORIGINS[item.origin]}"
            if (
                key is ComponentId.LIBREOFFICE
                and item.detail in OFFICE_IMAGE_MESSAGES.values()
            ):
                description = item.detail
            self.components.sources[key].setText(description)
            if key is ComponentId.LIBREOFFICE:
                self.components.install.setVisible(
                    item.state is not ComponentState.READY
                )

    def _display(self, result):
        snapshots, repair_needed = result
        self._draw_items(snapshots)
        self.components.repair.setVisible(repair_needed)
        self.components.message("Verificação local concluída.")

    def _gate(self):
        return (
            getattr(self.downloads.session, "usage_gate", None)
            if self.downloads
            else None
        )

    def _operation(self, page, fn, display, *, cancellable=False, pending=False):
        if (
            self._closing
            or self._maintenance_job is not None
            or (self.busy and not pending)
        ):
            page.message("Aguarde o término da operação em andamento.")
            return
        self._cancel.clear()
        self._launch.clear()
        self._opened = False
        self._activity = page
        self._activity_trigger = QApplication.focusWidget()
        if self._activity_trigger is not None and page.isAncestorOf(
            self._activity_trigger
        ):
            page.return_button.setFocus()
        else:
            self._activity_trigger = None
        with self._lock:
            self._phase, self._target, self._last_progress = "", None, None
        c = self.components
        c.refresh.setEnabled(False)
        for control in (
            *c.queries.values(),
            *c.updates.values(),
            c.repair,
            c.install,
            c.choose_install_folder,
            c.select,
            c.verify,
        ):
            control.setEnabled(False)
        self.diagnostics.run.setEnabled(False)
        page.progress.setRange(0, 0)
        page.progress.setVisible(
            self.settings.animations.isChecked() and windows_allows_motion()
        )
        page.message("Operação em andamento…")
        c.cancel.setVisible(cancellable)

        def work():
            check_profile_path(self.services.roots.state / "Componentes")
            return fn()

        self._maintenance_job = (self._worker.submit(work), display)
        self.timer.start()

    def _poll(self):
        if self._closing:
            return
        for future, show, page in list(self._reads):
            if future.done():
                self._reads.remove((future, show, page))
                try:
                    show(future.result())
                except Exception:
                    if show == self._loaded:
                        self._preferences_failed()
                    else:
                        page.message("Não foi possível ler os dados locais.")
        if self._save_future and self._save_future.done():
            if self._save_future.exception():
                self.prefs.message(
                    "Não foi possível salvar as preferências. Confira a pasta do perfil."
                )
            self._save_future = None
            self._flush()
        if self._maintenance_job:
            future, show = self._maintenance_job
            self._display_progress()
            if future.done():
                page = self._activity
                self._activity = self._maintenance_job = None
                self._target = None
                page.progress.hide()
                c = self.components
                c.show_installer(False)
                c.cancel.hide()
                c.refresh.setEnabled(True)
                for control in (
                    *c.queries.values(),
                    *c.updates.values(),
                    c.repair,
                    c.install,
                    c.choose_install_folder,
                    c.select,
                    c.verify,
                ):
                    control.setEnabled(True)
                self.diagnostics.run.setEnabled(True)
                try:
                    show(future.result())
                except Exception:
                    page.message(
                        "Não foi possível concluir a operação. Verifique os recursos locais."
                    )
                c.verify.setVisible(self.services.has_pending_installer)
                target = self._activity_trigger
                if (
                    target
                    and page.isVisible()
                    and page.return_button.hasFocus()
                    and target.isVisible()
                    and target.isEnabled()
                ):
                    target.setFocus()
                self._activity_trigger = None
        if not self._reads and not self._maintenance_job and not self._save_future:
            self.timer.stop()

    def _query(self, key):
        self._offers.pop(key, None)
        self.components.updates[key].hide()

        def show(result):
            item, offer, detail = result
            self._draw_items((item,))
            if offer:
                self._component_names[key] = item.display_name
                self._offers[key] = offer
                update = self.components.updates[key]
                update.setText(f"Aplicar versão {offer.version}")
                update.setAccessibleName(
                    f"Aplicar versão {offer.version} de {item.display_name} · {PURPOSE[key][0]}"
                )
                self.components.updates[key].show()
            self.components.message(f"{item.display_name} · {detail}")

        gate = self._gate()
        self._operation(self.components, partial(self.services.query, key, gate), show)

    def _update(self, key):
        offer = self._offers.get(key)
        if self.busy or not offer:
            return
        if confirm(
            self.components,
            "Aplicar atualização?",
            (
                f"Baixar e testar a versão oficial {offer.version} do yt-dlp neste computador? "
                "Ela só será aplicada se passar nas verificações automáticas."
                if key is ComponentId.YT_DLP
                else f"Baixar e aplicar a versão homologada {offer.version} de {PURPOSE[key][0]} ({self._component_names[key]}) no seu perfil do EduDownloader?"
            ),
            "Aplicar atualização",
            "Manter versão",
        ):
            gate = self._gate()
            self._operation(
                self.components,
                partial(
                    self.services.update, offer, gate, self._cancel, self._progress
                ),
                self._after_change,
                cancellable=True,
            )

    def _repair(self):
        if not self.busy and confirm(
            self.components,
            "Reparar yt-dlp?",
            "Desativar o ponteiro inválido e verificar a cópia original?",
            "Reparar",
            "Voltar",
        ):
            self._operation(
                self.components,
                partial(self.services.repair, self._gate()),
                self._after_change,
            )

    def _after_change(self, message):
        for key in self._offers:
            self.components.updates[key].hide()
        self._offers.clear()
        self._component_names.clear()
        if self.services.has_pending_installer:
            self.components.message(message)
            return

        def show(result):
            self._display(result)
            self.components.message(message)

        self._operation(self.components, self.services.refresh, show)

    def _choose_office(self):
        if not self.busy:
            self._directory(
                self.components,
                "Selecionar LibreOffice existente",
                lambda folder: self._operation(
                    self.components,
                    partial(self.services.select_office, folder),
                    self._after_change,
                ),
            )

    def _progress(self, done, total):
        with self._lock:
            self._last_progress = done, total

    def _choose_install_folder(self):
        def chosen(path):
            def show(folder):
                self._install_folder = folder
                self.components.message(
                    f"Destino escolhido para o LibreOffice: {folder}"
                )

            # A validação e a instalação compartilham o mesmo instalador e
            # precisam respeitar a ordem de escolha do destino.
            self._operation(
                self.components,
                lambda: self.services.installer.destination_parent(Path(path)),
                show,
            )

        if not self.busy:
            self._directory(
                self.components,
                "Escolher pasta curta e vazia para a instalação",
                chosen,
            )

    def _change_phase(self, phase):
        with self._lock:
            self._phase = phase

    def _await_launch(self, parent):
        with self._lock:
            self._target = parent
            self._phase = "ready"
        self._launch.wait()
        return None if self._cancel.is_set() else parent

    def _install(self):
        if self.busy or not confirm(
            self.components,
            "Preparar LibreOffice?",
            "Baixar o instalador oficial verificado do LibreOffice para o EduDownloader? "
            "A abertura do instalador será solicitada após o download.",
            "Preparar instalador",
            "Voltar",
        ):
            return

        def install():
            snapshot = self.services.manager.refresh(ComponentId.LIBREOFFICE)
            if snapshot.state is ComponentState.READY:
                return "LibreOffice já disponível."
            result = self.services.installer.install(
                cancel=self._cancel,
                phase=self._change_phase,
                progress=self._progress,
                await_launch=self._await_launch,
                destination_parent=self._install_folder,
                repair=snapshot.origin is ComponentOrigin.MANAGED,
            )
            return self.services.office_result(result)

        self._operation(self.components, install, self._after_change, cancellable=True)

    def _display_progress(self):
        with self._lock:
            numbers = self._last_progress
            phase, target = self._phase, self._target
            self._phase = ""
            self._last_progress = None
        page = self._activity
        if numbers and numbers[1]:
            done, total = numbers
            page.progress.setRange(0, 100)
            page.progress.show()
            page.progress.setValue(min(100, int(done * 100 / total)))
        if phase == "ready":
            self.components.target.setText(str(target))
            self.components.show_installer(True)
            self.components.message(
                "Instalador verificado. Copie o destino e abra o instalador oficial."
            )
        elif phase in ("installer", "installer_opened"):
            self._opened = True
            self.components.cancel.hide()
            self.components.show_installer(False)
            self.components.message(
                "Conclua ou cancele a instalação na janela oficial do LibreOffice."
            )
        elif phase == "verify":
            self.components.message("Verificando a instalação…")

    def _open_installer(self):
        if self._target and not self._opened and not self._cancel.is_set():
            self._opened = True
            self.components.show_installer(False)
            self.components.cancel.hide()
            self._launch.set()

    def _copy_target(self):
        if self._target:
            QApplication.clipboard().setText(str(self._target))
            self.components.message("Destino copiado para usar no instalador.")

    def _verify(self):
        def verify():
            return self.services.office_result(
                self.services.installer.finish_pending_installation()
            )

        self._operation(self.components, verify, self._after_change, pending=True)

    def _cancel_job(self):
        if self._opened:
            self.components.message(
                "Conclua ou cancele a instalação na janela oficial."
            )
        else:
            self._cancel.set()
            self._launch.set()
            self.components.cancel.hide()
            self.components.show_installer(False)
            self.components.message("Cancelamento solicitado…")

    def _show_diagnostics(self, rows):
        for (_, state, detail), (status, description) in zip(
            rows, self.diagnostics.rows, strict=True
        ):
            status.set_message(
                "sucesso"
                if state in ("Acessível", STATES[ComponentState.READY])
                else "atencao",
                state,
            )
            description.setText(detail)
        self.diagnostics.message("Diagnóstico local concluído.")
        self.diagnostics.time.setText(
            datetime.now().strftime("Última verificação em %d/%m/%Y às %H:%M:%S")
        )

    def _license(self):
        key = self.about.licenses.currentText()

        def show(content):
            if key == self.about.licenses.currentText():
                self.about.viewer.setPlainText(content)
                self.about.viewer.show()
                self.about.viewer.setFocus()

        self._read(partial(license_text, key), show, self.about)

    def begin_close(self):
        if self._closing:
            return
        self._closing = True
        self.timer.stop()
        self._cancel.set()
        self._launch.set()
        if self._picker:
            self._picker.reject()
        if self._writes:
            self._io.submit(_write_preferences, self.profile, self._writes)
            self._writes = {}
        self._stop_future = self._io.submit(lambda: None)
        self._io.shutdown(wait=False)
        # O instalador oficial pertence ao usuário. Sua coleta mantém staging e locks
        # válidos até o encerramento da janela externa, inclusive após sair do loop Qt.
        self._worker_stop = self._worker.submit(self._finish_pending)
        self._worker.shutdown(wait=False)

    def _finish_pending(self):
        from time import sleep

        while self.services.has_pending_installer:
            result = self.services.installer.finish_pending_installation()
            if not self.services.has_pending_installer:
                self.services.office_result(result)
            else:
                sleep(0.2)

    @property
    def stopped(self):
        return self._closing and self._stop_future.done() and self._worker_stop.done()

    def wait_closed(self):
        self.begin_close()
        self._worker.shutdown(wait=True)
        self._io.shutdown(wait=True)
