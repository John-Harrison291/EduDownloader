"""Acesso tardio aos componentes gerenciados para evitar imports circulares."""

from pathlib import Path


def active_component(base_dir: Path, name: str):
    from component_updates import active_component as resolve

    return resolve(base_dir, name)


def active_ocr(base_dir: Path):
    from component_updates import active_ocr as resolve

    return resolve(base_dir)


def component_use(base_dir: Path, *names: str):
    from component_updates import component_use as lease

    return lease(base_dir, *names)
