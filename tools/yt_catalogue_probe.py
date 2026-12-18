"""Sondagens com dados efêmeros. Executar somente em runner descartável sem segredos."""

import json
import os
from pathlib import Path
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import subprocess
from verify_yt_release import read_file, require, sha, MAX_BINARY_BYTES
from yt_dlp_update import VERSION_ARGUMENTS


def media_test(folder, candidate):
    exe = folder / "yt-dlp.exe"
    wanted = next(
        a["sha256"]
        for a in candidate["assets"]
        if a["files"][0]["target"] == "yt-dlp.exe"
    )
    events = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            events.append(self.path)
            if self.path not in ["/media.mpd", "/broken.mpd"]:
                self.send_error(404)
                return
            payload = (
                b"""<?xml version="1.0" encoding="UTF-8"?>
    <MPD xmlns="urn:mpeg:dash:schema:mpd:2011" type="static" minBufferTime="PT1S" mediaPresentationDuration="PT10S">
    <Period duration="PT10S"><AdaptationSet mimeType="video/mp4" codecs="avc1.4d401f" contentType="video">
    <Representation id="edu-local" bandwidth="200000" width="640" height="360"><BaseURL>clip.mp4</BaseURL></Representation>
    </AdaptationSet></Period></MPD>"""
                if self.path == "/media.mpd"
                else b"<MPD><Period></MPD>"
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/dash+xml")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    with (
        tempfile.TemporaryDirectory() as tmp,
        ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server,
    ):
        scratch = Path(tmp)
        dest = scratch / "yt-dlp.exe"
        content = read_file(exe, MAX_BINARY_BYTES)
        require(sha(content) == wanted, "Candidata alterada")
        with dest.open("xb") as handle:
            handle.write(content)
        root = os.environ["SystemRoot"]
        env = dict(
            SystemRoot=root,
            WINDIR=root,
            PATH=str(Path(root) / "System32"),
            TMP=tmp,
            TEMP=tmp,
            HOME=tmp,
            USERPROFILE=tmp,
            APPDATA=tmp,
            LOCALAPPDATA=tmp,
            NO_PROXY="127.0.0.1",
        )

        def run(args, valid=True):
            require(
                sha(read_file(dest, MAX_BINARY_BYTES)) == wanted, "Candidata alterada"
            )
            return bounded([str(dest), *args], env, tmp, valid)

        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            require(
                run(VERSION_ARGUMENTS) == candidate["version"].encode(),
                "Versão divergente",
            )
            args = [
                *VERSION_ARGUMENTS[:-1],
                "--no-cache-dir",
                "--no-check-formats",
                "--no-warnings",
                "--proxy",
                "",
                "--simulate",
                "--dump-single-json",
                "--format",
                "bestvideo/best",
            ]
            origin = f"http://127.0.0.1:{server.server_port}/"
            info = json.loads(run([*args, origin + "media.mpd"]))
            require(
                info["height"] == 360
                and info["url"] == origin + "clip.mp4"
                and "edu-local" in info["format_id"],
                "MPD inválido",
            )
            require(
                run([*args, origin + "broken.mpd"], False) in (b"null", b""),
                "Erro não detectado",
            )
            require(
                events == ["/media.mpd", "/broken.mpd"]
                and sha(read_file(dest, MAX_BINARY_BYTES)) == wanted,
                "Sequência divergente",
            )
        finally:
            server.shutdown()
            th.join(5)


def bounded(command, env, tmp, valid):
    # Lê no máximo 1 MiB + 1 byte, mesmo se o processo não encerrar.
    result = []
    with subprocess.Popen(
        command,
        env=env,
        cwd=tmp,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        shell=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as proc:

        def read():
            result.append(proc.stdout.read(1048577))

        worker = threading.Thread(target=read, daemon=True)
        worker.start()
        try:
            worker.join(45)
            require(
                result and len(result[0]) <= 1048576,
                "Sonda excedeu o tempo ou limite de saída",
            )
            require(proc.wait(timeout=5) == (0 if valid else 1), "Retorno inesperado")
            return result[0].strip()
        finally:
            if proc.poll() is None:
                try:
                    subprocess.run(
                        [
                            str(Path(env["SystemRoot"]) / "System32/taskkill.exe"),
                            "/PID",
                            str(proc.pid),
                            "/T",
                            "/F",
                        ],
                        shell=False,
                        env=env,
                        cwd=tmp,
                        timeout=8,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    worker.join(4)
