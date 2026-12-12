"""Preferências do produto gravadas exclusivamente na raiz da candidata."""

from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
from threading import RLock

from PySide6.QtCore import QLockFile, QSettings

from constants import APP_VERSION
from paths import (
    InvalidLocalDataPath,
    LocalDataPathUnavailable,
    get_app_dir as product_base_directory,
    get_office_user_directory,
    get_runtime_state_dir,
    get_settings_path,
)
from settings import (
    load_settings,
    save_settings,
    settings_readable as settings_readable,
)

from .session import check_profile_path

VERSION = APP_VERSION
profile_lock = RLock()


def check_isolated_profile(path):
    check_profile_path(path)
    reserved = {product_base_directory()}
    try:
        reserved.add(get_runtime_state_dir().resolve())
        reserved.add(get_office_user_directory().resolve())
    except (InvalidLocalDataPath, LocalDataPathUnavailable):
        pass
    target = path.resolve()
    if any(
        target.is_relative_to(root) or root.is_relative_to(target) for root in reserved
    ):
        raise ValueError(
            "O perfil isolado precisa de uma pasta própria, fora das raízes de produção."
        )


@contextmanager
def profile_transaction(profile):
    path = profile_settings_path(profile)
    path.parent.mkdir(parents=True, exist_ok=True)
    with profile_lock:
        lock_path = path.with_name(".preferences-qt.lock")
        check_profile_path(lock_path)
        lock = QLockFile(str(lock_path))
        if not lock.tryLock(3000):
            raise OSError("Outra instância está atualizando as preferências.")
        try:
            yield path
        finally:
            lock.unlock()


def migrate_profile(legacy_json, destination, legacy_ini=None):
    """Importa um snapshot em um perfil novo. A entrada anterior continua reversível."""
    legacy_json, destination = Path(legacy_json), Path(destination)
    check_profile_path(legacy_json)
    check_isolated_profile(destination)
    if legacy_ini is not None:
        legacy_ini = Path(legacy_ini)
        check_profile_path(legacy_ini)
    destination.parent.mkdir(parents=True, exist_ok=True)
    lock_path = destination.with_name(f".{destination.name}.migration.lock")
    check_profile_path(lock_path)
    lock = QLockFile(str(lock_path))
    if not lock.tryLock(3000):
        raise OSError("Outra instância está importando este perfil.")
    try:
        if destination.exists():
            raise FileExistsError("Escolha uma pasta nova para importar o perfil.")
        with tempfile.TemporaryDirectory(
            prefix=".qt-import-", dir=destination.parent
        ) as tmp:
            stage = Path(tmp) / "perfil"
            stage.mkdir()
            original = legacy_json.read_bytes()
            if not isinstance(json.loads(original.decode("utf-8")), dict):
                raise ValueError("O formato das preferências é inválido.")
            (stage / "settings.json").write_bytes(original)
            if legacy_ini is not None:
                ini_path = stage / "JanelaQt.ini"
                ini_path.write_bytes(legacy_ini.read_bytes())
                store = QSettings(str(ini_path), QSettings.Format.IniFormat)
                store.allKeys()
                if store.status() != QSettings.Status.NoError:
                    raise ValueError("Não foi possível ler o arquivo de aparência Qt.")
            stage.rename(destination)
    finally:
        lock.unlock()
    return destination


def profile_settings_path(profile):
    path = get_settings_path(profile)
    check_profile_path(path)
    return path


def load_profile(profile):
    with profile_transaction(profile) as path:
        return load_settings(path, repair_existing=False)


def update_profile(profile, changes):
    """Mescla sob uma trava para preservar outras ferramentas e perfis ilegíveis."""
    with profile_transaction(profile) as path:
        preferences = load_settings(path, repair_existing=False)
        for key, value in changes.items():
            if key in ("dialog_folders", "pdf_preferences") and isinstance(value, dict):
                preferences[key] = {**preferences.get(key, {}), **value}
            else:
                preferences[key] = value
        return save_settings(preferences, path)
