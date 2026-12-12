"""Única fronteira da janela Qt com os contratos de download do produto."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path

from constants import CONTENT_TYPE_AUDIO, CONTENT_TYPE_VIDEO, VIDEO_QUALITIES
from download_queue import DownloadQueue, DownloadQueueError, QueueState
from downloader import DownloadRequest, DownloadService, DownloadServiceError
from mp3_quality import DEFAULT_MP3_QUALITY, MP3_QUALITY_OPTIONS
from paths import ComponentRoots, get_downloads_dir, get_log_path, open_downloads_dir
from utils import format_duration, format_size, is_valid_url

VIDEO = CONTENT_TYPE_VIDEO
AUDIO = CONTENT_TYPE_AUDIO
VIDEO_OPTIONS = VIDEO_QUALITIES
AUDIO_OPTIONS = tuple(profile.display_label for profile in MP3_QUALITY_OPTIONS)
DEFAULT_AUDIO = DEFAULT_MP3_QUALITY.display_label
TERMINAL = frozenset((QueueState.ERROR, QueueState.COMPLETED, QueueState.CANCELLED))


def transfer_details(progress):
    parts = []
    if progress.speed is not None and progress.speed >= 0:
        parts.append(f"{format_size(progress.speed)}/s")
    if progress.eta is not None and progress.eta >= 0:
        parts.append(f"Restam {format_duration(progress.eta)}")
    return " · ".join(parts)


def validated_link(text):
    link = text.strip()
    if not is_valid_url(link):
        raise ValueError("Informe um link válido que comece com http:// ou https://.")
    return link


def request_for(link, kind, video_quality, audio_quality, destination):
    profile = next(
        (p for p in MP3_QUALITY_OPTIONS if p.display_label == audio_quality), None
    )
    if profile is None:
        raise ValueError("Selecione uma qualidade MP3 válida.")
    return DownloadRequest(
        validated_link(link), kind, video_quality, destination, profile
    )


def check_profile_path(path):
    if not path.is_absolute() or any(
        p.is_symlink() or p.is_junction() for p in (path, *path.parents)
    ):
        raise OSError("Perfil do aplicativo indisponível.")


class ProfileDownloadService(DownloadService):
    def start(self, request):
        if request.destination_dir is None:
            try:
                check_profile_path(get_downloads_dir(self.base_dir))
            except OSError:
                raise DownloadServiceError("Pasta de downloads indisponível.") from None
        super().start(request)


def create_queue(profile):
    check_profile_path(get_log_path(profile))
    check_profile_path(get_downloads_dir(profile))
    service = ProfileDownloadService(
        profile, component_roots=ComponentRoots.for_profile(profile)
    )
    try:
        return DownloadQueue(service)
    except Exception:
        service.close()
        raise


def open_default_folder(profile):
    check_profile_path(get_downloads_dir(profile))
    open_downloads_dir(profile)


def open_result(item, destination, folder, opener):
    result = item.result
    if item.state != QueueState.COMPLETED or result is None:
        raise OSError("O material ainda não foi concluído.")
    path = result.final_output_path
    root = item.request.destination_dir or destination
    suffix = ".mp3" if item.request.content_type == AUDIO else ".mp4"
    if (
        not path.is_absolute()
        or path.suffix.lower() != suffix
        or any(p.is_symlink() or p.is_junction() for p in (path, *path.parents))
        or not path.resolve(strict=True).is_relative_to(root.resolve(strict=True))
        or not result.is_current()
    ):
        raise OSError("O arquivo concluído está indisponível.")
    opener(path.parent if folder else path)


class DownloadSession:
    """A preparação, abertura no Windows e espera de saída ocorrem fora da UI."""

    def __init__(self, profile, queue_factory=create_queue, opener=None):
        self.profile = Path(profile)
        self.destination = get_downloads_dir(self.profile)
        self._opener = opener if opener is not None else os.startfile
        self._io = ThreadPoolExecutor(max_workers=1, thread_name_prefix="downloads-qt")
        self.startup = self._io.submit(queue_factory, self.profile)
        self.opening = None
        self.closing = None

    @property
    def queue(self):
        if self.startup.done() and self.startup.exception() is None:
            return self.startup.result()
        return None

    def open(self, item_id=None, *, folder=False):
        if self.closing is not None or self.opening is not None:
            raise DownloadQueueError("Aguarde a abertura da pasta ou do material.")
        if item_id is None:
            self.opening = self._io.submit(open_default_folder, self.profile)
        else:
            item = self.queue.get(item_id)
            self.opening = self._io.submit(
                open_result, item, self.destination, folder, self._opener
            )

    @property
    def usage_gate(self):
        queue = self.queue
        if self.closing is None and queue is not None:
            return queue.usage_gate
        return None

    def begin_close(self):
        if self.closing is None:
            if self.queue is not None:
                self.queue.shutdown(timeout=0)
            self.closing = self._io.submit(self._finish)
            self._io.shutdown(wait=False)

    def _finish(self):
        queue = self.queue
        if queue is not None:
            while not queue.shutdown(timeout=1):
                pass  # Cada nova espera permite recuperar falhas de cancelamento/close.

    def wait_closed(self):
        self.begin_close()
        self.closing.result()
        self._io.shutdown(wait=True)

    @property
    def stopped(self):
        return (
            self.closing is not None
            and self.closing.done()
            and not self.closing.exception()
            and (self.queue is None or self.queue.is_closed)
        )
