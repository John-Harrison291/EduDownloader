"""Sonda curta das duas rotas do downloader em loopback, sem entradas do professor."""

import re
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from component_runtime import component_use, verified_executables
from component_smoke import run_probe
from yt_dlp_update import UpdateError, _sha256_file


def probe(base, binary, digest, cancel):
    from downloader import (
        CONTENT_TYPE_AUDIO,
        CONTENT_TYPE_VIDEO,
        VIDEO_QUALITIES,
        DownloadRequest,
        ToolPaths,
        build_download_command,
    )

    with (
        component_use(base, "deno", "ffmpeg-ffprobe"),
        tempfile.TemporaryDirectory(prefix="compat-") as scratch,
    ):
        work = Path(scratch)
        (deno,) = verified_executables(base, "deno")
        ffmpeg, ffprobe = verified_executables(base, "ffmpeg-ffprobe")
        tools = ToolPaths(binary, ffmpeg, ffprobe, deno)
        version = re.match(
            rb"deno (\d+\.\d+\.\d+)", run_probe([str(deno), "--version"], work, cancel)
        )
        if not version:
            raise UpdateError("incompatible_deno")
        clip = work / "sample.mp4"
        run_probe(
            [
                str(ffmpeg),
                "-nostdin",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=black:s=64x64:r=8:d=1",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:duration=1",
                "-c:v",
                "mpeg4",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
                str(clip),
            ],
            work,
            cancel,
        )
        content = clip.read_bytes()

        class Clip(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def setup(self):
                self.request.settimeout(2)
                super().setup()

            def do_GET(self):
                if self.path != "/check.mp4":
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                if self.command == "GET":
                    self.wfile.write(content)

            do_HEAD = do_GET

        with HTTPServer(("127.0.0.1", 0), Clip) as server:
            worker = threading.Thread(
                target=server.serve_forever, args=(0.1,), daemon=True
            )
            worker.start()
            try:
                url = "http://" + f"127.0.0.1:{server.server_port}/check.mp4"
                for mode, extension in (
                    (CONTENT_TYPE_VIDEO, "mp4"),
                    (CONTENT_TYPE_AUDIO, "mp3"),
                ):
                    dest = work / extension
                    dest.mkdir()
                    request = DownloadRequest(url, mode, VIDEO_QUALITIES[0], dest)
                    command = build_download_command(request, tools, dest)
                    command[1:1] = [
                        "--no-plugin-dirs",
                        "--no-cache-dir",
                        "--proxy",
                        "",
                        "--verbose",
                    ]
                    if _sha256_file(binary) != digest:
                        raise UpdateError("binary_hash_mismatch")
                    output = run_probe(command, work, cancel, timeout=35, stderr=True)
                    if not re.search(
                        rb"JS runtimes: deno-" + re.escape(version[1]) + rb"(?=\s|,|$)",
                        output,
                    ):
                        raise UpdateError("incompatible_deno")
                    (result,) = dest.rglob("*." + extension)
                    kinds = run_probe(
                        [
                            str(ffprobe),
                            "-v",
                            "error",
                            "-show_entries",
                            "stream=codec_type",
                            "-of",
                            "csv=p=0",
                            str(result),
                        ],
                        work,
                        cancel,
                    ).splitlines()
                    expected = (
                        {b"audio", b"video"} if extension == "mp4" else {b"audio"}
                    )
                    if set(kinds) != expected:
                        raise UpdateError("incompatible_media")
            finally:
                server.shutdown()
                worker.join(timeout=3)
