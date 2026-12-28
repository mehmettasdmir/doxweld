import argparse
import ctypes
import json
import os
import socket
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from pathlib import Path
import uvicorn
from backend.core.config import TEMP_DIR, get_resource_root
from backend.core.file_utils import prune_stale_temp_dirs
from backend.routers.desktop import register_launch_files, register_save_target, reveal_saved_path

_LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_LOG_FILE = TEMP_DIR / "doxweld.log"


def write_log(message: str) -> None:
    try:
        TEMP_DIR.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with _LOG_FILE.open("a", encoding="utf-8") as handle:
            handle.write(f"[{stamp}] {message}\n")
    except OSError:
        pass


def show_error_dialog(title: str, message: str) -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
            return
        except Exception:
            pass
    if sys.stderr is not None:
        print(f"{title}: {message}", file=sys.stderr)


class DesktopApi:
    def __init__(self) -> None:
        self._window = None

    def attach(self, window) -> None:
        self._window = window

    def choose_save_path(self, filename: str) -> dict:
        if self._window is None:
            return {"cancelled": True, "token": None, "path": None}
        import webview

        safe_name = Path(filename or "doxweld-output").name
        selection = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            save_filename=safe_name,
        )
        if not selection:
            return {"cancelled": True, "token": None, "path": None}
        target_path = Path(selection[0] if isinstance(selection, (list, tuple)) else str(selection))
        token = register_save_target(target_path)
        return {"cancelled": False, "token": token, "path": str(target_path)}

    def reveal_in_explorer(self, path: str) -> dict:
        return {"revealed": bool(reveal_saved_path(path))}


def bind_local_socket(preferred: int = 8000) -> tuple[socket.socket, int]:
    for candidate in (preferred, 0):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", candidate))
            sock.listen(128)
            port = int(sock.getsockname()[1])
            return sock, port
        except OSError:
            sock.close()
    raise OSError("Yerel port açılamadı.")


def wait_for_server(url: str, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with _LOCAL_OPENER.open(f"{url}/api/ping", timeout=2) as response:
                if response.status == 200:
                    return True
        except Exception:
            time.sleep(0.04)
    return False


def emit_check_output(payload: dict, check_out: str | None = None) -> int:
    output = json.dumps(payload, ensure_ascii=False)
    if check_out:
        out_path = Path(check_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
    if sys.stdout is not None:
        print(output)
    return 0 if payload.get("ok") else 1


def run_self_check(url: str, check_out: str | None = None) -> int:
    with _LOCAL_OPENER.open(f"{url}/api/health", timeout=15) as health_resp:
        health_data = json.loads(health_resp.read().decode("utf-8"))
        health_status = health_resp.status
    with _LOCAL_OPENER.open(f"{url}/", timeout=10) as index_resp:
        html = index_resp.read().decode("utf-8")
        index_status = index_resp.status
    external_tools = health_data.get("external_tools", {})
    payload = {
        "ok": health_status == 200 and index_status == 200 and "<title>Doxweld</title>" in html,
        "url": url,
        "health_status": health_status,
        "index_status": index_status,
        "app": health_data.get("app"),
        "version": health_data.get("version"),
        "libreoffice": external_tools.get("libreoffice", {}).get("available"),
        "libreoffice_version": external_tools.get("libreoffice", {}).get("version"),
        "ghostscript": external_tools.get("ghostscript", {}).get("available"),
        "ghostscript_version": external_tools.get("ghostscript", {}).get("version"),
    }
    return emit_check_output(payload, check_out)


def run_gui_check(url: str, check_out: str | None = None) -> int:
    import webview

    result: dict = {"ok": False, "error": "GUI zaman aşımına uğradı."}
    done_event = threading.Event()
    webview.settings["ALLOW_DOWNLOADS"] = True
    api = DesktopApi()
    icon_path = get_resource_root() / "assets" / "doxweld.ico"
    window = webview.create_window(
        "Doxweld",
        url,
        width=1200,
        height=800,
        background_color="#141416",
        hidden=True,
        js_api=api,
    )
    api.attach(window)

    def probe() -> None:
        try:
            deadline = time.time() + 12.0
            probe_data = None
            while time.time() < deadline:
                raw = window.evaluate_js(
                    "JSON.stringify({title: document.title, hasApi: typeof window.pywebview?.api?.choose_save_path === 'function', bodyLen: (document.getElementById('root')?.innerHTML || '').length})"
                )
                if raw:
                    parsed = json.loads(raw) if isinstance(raw, str) else raw
                    if parsed.get("bodyLen", 0) > 50 and parsed.get("hasApi"):
                        probe_data = parsed
                        break
                time.sleep(0.25)
            if not probe_data:
                result.clear()
                result.update({"ok": False, "error": "WebView2 arayüzü veya köprüsü zamanında yüklenemedi."})
            else:
                result.clear()
                result.update(
                    {
                        "ok": probe_data.get("title") == "Doxweld" and bool(probe_data.get("hasApi")),
                        "title": probe_data.get("title"),
                        "has_save_api": bool(probe_data.get("hasApi")),
                        "root_html_len": probe_data.get("bodyLen"),
                        "url": url,
                    }
                )
        except Exception as exc:
            result.clear()
            result.update({"ok": False, "error": str(exc)})
        finally:
            done_event.set()
            try:
                window.destroy()
            except Exception:
                pass

    def watchdog() -> None:
        if not done_event.wait(22.0):
            try:
                window.destroy()
            except Exception:
                pass

    threading.Thread(target=watchdog, daemon=True).start()
    start_kwargs = {}
    if icon_path.is_file():
        start_kwargs["icon"] = str(icon_path)
    webview.start(probe, **start_kwargs)
    return emit_check_output(result, check_out)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    threading.Thread(target=prune_stale_temp_dirs, daemon=True).start()
    parser = argparse.ArgumentParser(description="Doxweld Masaüstü Başlatıcısı")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--browser", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--check-gui", action="store_true")
    parser.add_argument("--check-out", type=str, default=None)
    parser.add_argument("--tool", type=str, default=None)
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()

    launch_paths = [Path(raw) for raw in (args.files or []) if Path(raw).is_file()]
    if launch_paths:
        register_launch_files(launch_paths, tool_id=args.tool)

    try:
        sock, port = bind_local_socket(args.port)
    except OSError as exc:
        write_log(f"Port hatası: {exc}")
        if not args.check and not args.check_gui:
            show_error_dialog("Doxweld", f"Yerel sunucu başlatılamadı: {exc}")
        return 1

    from backend.main import app

    os.environ["DOXWELD_ALLOWED_PORT"] = str(port)
    url = f"http://127.0.0.1:{port}"
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        ws="none",
        log_level="warning",
        log_config=None,
    )
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()

    try:
        if not wait_for_server(url):
            msg = "Doxweld yerel sunucusu başlatılamadı."
            write_log(msg)
            if args.check or args.check_gui:
                emit_check_output({"ok": False, "error": msg}, args.check_out)
            else:
                show_error_dialog("Doxweld", f"{msg}\nLog: {_LOG_FILE}")
            return 1

        if args.check:
            return run_self_check(url, args.check_out)

        if args.check_gui:
            return run_gui_check(url, args.check_out)

        if sys.stdout is not None:
            print(f"Doxweld çalışıyor: {url}")

        opened_webview = False
        if not args.browser:
            try:
                import webview

                webview.settings["ALLOW_DOWNLOADS"] = True
                api = DesktopApi()
                icon_path = get_resource_root() / "assets" / "doxweld.ico"
                window = webview.create_window(
                    "Doxweld",
                    url,
                    width=1360,
                    height=860,
                    min_size=(960, 640),
                    background_color="#141416",
                    js_api=api,
                )
                api.attach(window)
                start_kwargs = {}
                if icon_path.is_file():
                    start_kwargs["icon"] = str(icon_path)
                webview.start(**start_kwargs)
                opened_webview = True
            except Exception as exc:
                write_log(f"PyWebView başlatılamadı: {exc}\n{traceback.format_exc()}")
                if sys.stdout is not None:
                    print(f"PyWebView açılamadı ({exc}), sistem tarayıcısı kullanılıyor.")
                else:
                    show_error_dialog(
                        "Doxweld",
                        f"Masaüstü penceresi (WebView2) açılamadı:\n{exc}\n\nLog: {_LOG_FILE}",
                    )
                    return 1

        if not opened_webview and (args.browser or sys.stdout is not None):
            webbrowser.open(url)
            try:
                while thread.is_alive():
                    time.sleep(0.5)
            except KeyboardInterrupt:
                pass
        return 0
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        try:
            sock.close()
        except OSError:
            pass


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        write_log(traceback.format_exc())
        show_error_dialog("Doxweld", f"Beklenmeyen bir başlatma hatası oluştu.\nLog: {_LOG_FILE}")
        raise SystemExit(1)
