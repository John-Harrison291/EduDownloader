"""Acesso tardio aos componentes gerenciados para evitar imports circulares."""

from pathlib import Path
from paths import get_tool_path


def verified_executables(base_dir, component):
    from component_updates import verify_bundled

    if component == "yt-dlp":
        from yt_dlp_update import resolve_active_yt_dlp

        runtime = resolve_active_yt_dlp(base_dir)
        if not runtime.managed:
            verify_bundled(base_dir, component)
        return (runtime.path,)
    names = {
        "ffmpeg-ffprobe": ("ffmpeg.exe", "ffprobe.exe"),
        "deno": ("deno.exe",),
    }[component]
    managed = active_component(base_dir, component)
    if managed:
        return tuple(managed[0] / name for name in names)
    paths = tuple(get_tool_path(name, base_dir) for name in names)
    verify_bundled(base_dir, component)
    if paths != tuple(get_tool_path(name, base_dir) for name in names):
        raise OSError("component_path_changed")
    return paths


def active_component(base_dir: Path, name: str):
    from component_updates import active_component as resolve

    return resolve(base_dir, name)


def active_ocr(base_dir: Path):
    from component_updates import active_ocr as resolve

    return resolve(base_dir)


def component_use(base_dir: Path, *names: str):
    from component_updates import component_use as lease

    return lease(base_dir, *names)
