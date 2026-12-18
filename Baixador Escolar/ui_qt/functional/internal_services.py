"""Contratos de manutenção e diagnóstico da candidata, restritos ao seu perfil."""

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
import os
import re
import sys

from component_manager import (
    ComponentId,
    ComponentManager,
    ComponentOrigin,
    ComponentState,
)
from constants import APP_NAME as APP_NAME, APP_VERSION as APP_VERSION
from documents_component import (
    DocumentsComponentService,
    DocumentsComponentStatus,
    OFFICE_IMAGE_MESSAGES,
)
from libreoffice_image import cancellable_office_verification
from paths import ComponentRoots, get_app_dir, get_downloads_dir, probe_directory
from yt_dlp_update import (
    UpdateCheckStatus,
    UpdateStatus,
    YtDlpUpdateService,
    resolve_active_yt_dlp,
)

from .profile import load_profile, profile_settings_path, update_profile
from .session import check_profile_path

PURPOSE = {
    ComponentId.YT_DLP: ("Downloads", "Obtém os vídeos e áudios solicitados."),
    ComponentId.DENO: (
        "Compatibilidade de downloads",
        "Auxilia o processamento de links compatíveis.",
    ),
    ComponentId.FFMPEG_FFPROBE: (
        "Áudio e vídeo",
        "Lê informações de mídia e prepara o áudio dos vídeos.",
    ),
    ComponentId.LIBREOFFICE: (
        "Conversão de documentos",
        "O LibreOffice é opcional. Converte documentos, apresentações e planilhas em PDF. TXT funciona sem ele.",
    ),
    ComponentId.OCR: (
        "Reconhecimento de texto",
        "Lê texto de páginas digitalizadas na conversão para Word.",
    ),
}
STATES = {
    ComponentState.NOT_CHECKED: "Ainda não verificado",
    ComponentState.NOT_CONFIGURED: "Não configurado",
    ComponentState.READY: "Pronto",
    ComponentState.MISSING: "Ausente",
    ComponentState.INVALID: "Inválido",
    ComponentState.VERSION_MISMATCH: "Versão incompatível",
    ComponentState.CORRUPTED: "Falha de integridade",
    ComponentState.FAILED: "Verificação falhou",
}
ORIGINS = {
    ComponentOrigin.BUNDLED: "Distribuído com o aplicativo",
    ComponentOrigin.MANAGED: "Gerenciado pelo EduDownloader",
    ComponentOrigin.USER_PROVIDED: "Selecionado pelo usuário",
}


def office_check(profile, cancel_event=None, *, identify_only=False):
    with cancellable_office_verification(cancel_event):
        return _check_profile_office(profile, identify_only=identify_only)


def _check_profile_office(profile, *, identify_only):
    from libreoffice_managed import (
        configured_component_path,
        detected_component_check,
        documents_data_root,
    )

    settings = load_profile(profile)
    roots = ComponentRoots.for_profile(profile)
    service = DocumentsComponentService(component_base_dir=roots)
    if settings.get("documents_component_origin") == "MANAGED":
        directory = roots.office_data_override or documents_data_root()
        catalogue = roots if roots.production else profile
        preferred = configured_component_path(
            settings, directory, catalogue_root=catalogue
        )
        pointer = directory / "Componentes" / "active.json"
        if preferred is None and roots.production and not os.path.lexists(pointer):
            preferred = configured_component_path(
                settings, profile, catalogue_root=roots
            )
        if identify_only:
            return service.identify_candidate(preferred)
        return service.fast_check(preferred)
    if roots.production:
        return detected_component_check(
            settings, roots.bundled, service, identify_only=identify_only
        )
    return service.discover(
        settings.get("documents_component_path"), identify_only=identify_only
    )


def office_root(profile):
    """Raiz candidata para o serviço de prévia, que verifica a imagem antes de abrir o motor."""
    check = office_check(profile, identify_only=True)
    return check.component.root if check.component else None


@dataclass(frozen=True)
class Offer:
    component: ComponentId
    package: object
    version: str


def safe_version(version):
    # Só o número da versão pertence à projeção pública da sondagem local.
    return (
        version if version and re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,4}", version) else ""
    )


def _yt_error(code):
    if code in {
        "incompatible_platform",
        "incompatible_deno",
        "incompatible_media",
        "unknown_compatibility_rule",
        "component_probe_failed",
    }:
        return "Não foi possível confirmar a compatibilidade desta versão."
    if code in {"connection_unavailable", "network_failure", "http_failure"}:
        return "Não foi possível consultar o fornecedor. Confira a conexão."
    return {
        "key_changed": "A chave do fornecedor mudou. Aguarde uma verificação de segurança.",
        "component_release_revoked": "Esta versão foi bloqueada por segurança.",
        "vendor_downgrade": "Esta versão é anterior à última atualização verificada.",
        "insufficient_space": "Espaço insuficiente para validar a atualização.",
        "offer_changed": "A publicação mudou. Consulte novamente antes de aplicar.",
        "download_active": "Aguarde o fim dos downloads.",
    }.get(code, "Não foi possível validar o pacote. A atualização foi recusada.")


class Maintenance:
    def __init__(self, profile, cancel_event=None):
        self.profile = Path(profile)
        self.cancel_event = cancel_event
        self.roots = ComponentRoots.for_profile(self.profile)
        self.documents = DocumentsComponentService(component_base_dir=self.roots)
        self.manager = ComponentManager(
            base_dir=self.roots,
            documents_service=self.documents,
            documents_path=lambda: office_check(self.profile, self.cancel_event),
            documents_managed=lambda: (
                load_profile(self.profile).get("documents_component_origin")
                == "MANAGED"
            ),
        )

    @cached_property
    def managed(self):
        from component_updates import ComponentUpdateService

        return ComponentUpdateService(
            self.roots, office_data_root=self.roots.office_data_override
        )

    @cached_property
    def observer(self):
        from component_release_policy import ComponentReleaseObserver

        return ComponentReleaseObserver()

    @property
    def has_pending_installer(self):
        installer = self.__dict__.get("installer")
        return installer is not None and installer.has_pending_installer

    @cached_property
    def installer(self):
        from libreoffice_managed import LibreOfficeAcquisitionService

        return LibreOfficeAcquisitionService(
            self.roots,
            component_service=self.documents,
            user_data=True,
            data_root=self.roots.office_data_override,
        )

    def refresh(self):
        check_profile_path(self.roots.state / "Componentes")
        snapshots = self.manager.refresh_all()
        return snapshots, resolve_active_yt_dlp(self.roots).managed_issue is not None

    def diagnose(self):
        settings = load_profile(self.profile)
        folder = settings.get("dialog_folders", {}).get(
            "downloads.output"
        ) or get_downloads_dir(self.profile)
        rows = []
        for title, path in (
            ("Perfil do aplicativo", profile_settings_path(self.profile).parent),
            ("Pasta de downloads", folder),
        ):
            try:
                readable = probe_directory(path)["status"] == "ready"
            except OSError:
                readable = False
            rows.append(
                (
                    title,
                    "Acessível" if readable else "Requer atenção",
                    "A pasta permite leitura."
                    if readable
                    else "Confira a pasta em Configurações.",
                )
            )
        snapshots, _ = self.refresh()
        for item in snapshots:
            description = (
                item.display_name
                if item.state is ComponentState.READY
                else f"Verifique {item.display_name} em Componentes e atualizações."
            )
            rows.append(
                (
                    PURPOSE[item.component_id][0],
                    STATES[item.state],
                    item.detail
                    if item.detail in OFFICE_IMAGE_MESSAGES.values()
                    else description,
                )
            )
        return rows

    def yt_service(self, usage_gate):
        if usage_gate is None:
            raise RuntimeError("Downloads indisponíveis.")
        return YtDlpUpdateService(
            self.roots,
            usage_gate=usage_gate,
            vendor_updates=True,
        )

    def query(self, key, gate):
        item = self.manager.refresh(key)
        try:
            self.managed.refresh_catalogue()
        except (OSError, ValueError):
            if key is ComponentId.YT_DLP:
                return (
                    item,
                    None,
                    "Não foi possível verificar os bloqueios de segurança.",
                )
        if key is ComponentId.YT_DLP:
            check = self.yt_service(gate).check(cancel=self.cancel_event)
            if check.status is UpdateCheckStatus.NOT_APPROVED:
                return item, None, _yt_error(check.diagnostic_code)
            if check.status is UpdateCheckStatus.UPDATE_AVAILABLE:
                return (
                    item,
                    Offer(key, check.release, check.release.version),
                    "Versão oficial disponível. O aplicativo vai validá-la antes de usar.",
                )
            return (
                item,
                None,
                {
                    UpdateCheckStatus.UP_TO_DATE: "Versão atual nesta linha.",
                    UpdateCheckStatus.CHECK_FAILED: "Não foi possível consultar a versão.",
                }[check.status],
            )
        observation = self.observer.check(key, item.version)
        package = None
        if key is not ComponentId.LIBREOFFICE or item.origin is ComponentOrigin.MANAGED:
            package = self.managed.available(key, item.version)
        if package is not None:
            return (
                item,
                Offer(key, package, package.version),
                "Pacote homologado disponível.",
            )
        return (
            item,
            None,
            {
                "current": "Versão atual nesta linha.",
                "not-approved": "Versão publicada sem pacote homologado.",
                "offline": "Consulta indisponível sem conexão.",
                "failed": "Não foi possível consultar a versão.",
                "unsupported": "Consulta de versões indisponível.",
            }[observation.status],
        )

    def update(self, offer, gate, cancel, report):
        if offer.component is ComponentId.YT_DLP:
            result = self.yt_service(gate).update(
                offer.package, cancel=cancel, progress=report
            )
            status, code = result.status, result.diagnostic_code
        else:
            status, code = self.managed.update(
                offer.package, cancel=cancel, progress=report
            )
        if status is UpdateStatus.UPDATED:
            if code == "finalization_pending":
                return (
                    "Versão validada. Reabra o aplicativo para concluir a atualização."
                )
            if offer.component is ComponentId.LIBREOFFICE:
                self.remember_managed()
            return "Atualização concluída."
        if status is UpdateStatus.CANCELLED:
            return "Atualização cancelada."
        if status is UpdateStatus.BUSY or code in ("download_active", "component_busy"):
            return "Componente em uso. Tente novamente ao terminar a tarefa."
        if offer.component is ComponentId.YT_DLP:
            return _yt_error(code)
        return "A atualização não pôde ser concluída. Verifique o componente."

    def repair(self, gate):
        result = self.yt_service(gate).repair_invalid()
        if result.status is UpdateStatus.REPAIRED:
            item = self.manager.refresh(ComponentId.YT_DLP)
            if (
                item.state is ComponentState.READY
                and item.origin is ComponentOrigin.BUNDLED
            ):
                return "Ponteiro reparado. A versão original está pronta para uso."
            return "Ponteiro desativado. Verifique a disponibilidade da cópia original."
        if result.status is UpdateStatus.BUSY:
            return "Componente em uso. Aguarde a conclusão dos downloads."
        return "Não foi possível reparar o componente."

    def select_office(self, folder):
        with cancellable_office_verification(self.cancel_event):
            checked = self.documents.full_verify(folder)
        if checked.diagnostic_code in OFFICE_IMAGE_MESSAGES:
            return OFFICE_IMAGE_MESSAGES[checked.diagnostic_code]
        if checked.status is not DocumentsComponentStatus.AVAILABLE:
            return "A pasta selecionada não contém uma instalação compatível."
        update_profile(
            self.profile,
            {
                "documents_component_path": str(checked.component.root),
                "documents_component_origin": None,
            },
        )
        return "LibreOffice verificado e selecionado para conversões."

    def remember_managed(self):
        update_profile(
            self.profile,
            {"documents_component_origin": "MANAGED", "documents_component_path": None},
        )

    def office_result(self, result):
        from libreoffice_managed import AcquisitionStatus

        if result is None:
            return "Não há instalação pendente."
        if result.status is AcquisitionStatus.INSTALLED:
            self.remember_managed()
            return "LibreOffice verificado e disponível para conversões."
        if result.diagnostic_code == "installer_pending":
            return (
                "Conclua ou cancele na janela oficial. Depois, verifique a instalação."
            )
        if result.status is AcquisitionStatus.CANCELLED:
            return "Instalação cancelada."
        if result.status is AcquisitionStatus.BUSY:
            return "Componente ocupado. Aguarde a conclusão."
        return {
            **OFFICE_IMAGE_MESSAGES,
            "managed_path_too_long": "A pasta de destino é extensa demais para o instalador.",
            "insufficient_disk_space": "Espaço em disco insuficiente.",
            "installed_structure_invalid": "A instalação não passou pela verificação.",
        }.get(
            result.diagnostic_code, "Não foi possível concluir a instalação verificada."
        )


def license_text(key):
    app_dir = get_app_dir()
    notices = app_dir / "Licencas"
    own_license = (
        app_dir / "LICENSE"
        if getattr(sys, "frozen", False)
        else app_dir.parent / "LICENSE"
    )
    paths = {
        "EduDownloader": own_license,
        "Avisos de terceiros": notices / "THIRD_PARTY_NOTICES.txt",
        "Fontes e componentes": notices / "THIRD_PARTY_SOURCE_INFORMATION.txt",
        "Nunito Sans": Path(__file__).resolve().parents[1] / "fonts" / "OFL.txt",
    }
    path = paths[key]
    check_profile_path(path)
    with path.open("r", encoding="utf-8-sig") as src:
        return src.read(256_000)


def open_notices():
    directory = get_app_dir() / "Licencas"
    check_profile_path(directory)
    if not directory.is_dir():
        raise OSError("Pasta de licenças indisponível.")
    os.startfile(str(directory))
