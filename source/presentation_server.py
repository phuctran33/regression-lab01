"""Public, bounded entry point for the single Palmer notebook."""
import os
from contextvars import ContextVar
from pathlib import Path
from secrets import token_urlsafe

from jupyter_core.utils import ensure_async
from jupyter_server.services.kernels.handlers import KernelHandler
from jupyter_server.services.kernels.kernelmanager import AsyncMappingKernelManager
from tornado.web import RequestHandler
from traitlets.config import Config
from voila.app import Voila
from voila.shutdown_kernel_handler import VoilaShutdownKernelHandler
from voila.tornado.handler import TornadoVoilaHandler
from voila.tornado.kernel_websocket_handler import VoilaKernelWebsocketHandler

COOKIE = "palmer_session"
MAX_SESSIONS = 2
PUBLIC_ASSETS = ("/voila/static/", "/voila/templates/", "/voila/api/themes/", "/voila/labextensions/")
KERNEL_ENV = {
    "PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "VIRTUAL_ENV", "PYTHONPATH",
    "JUPYTER_PATH", "JUPYTER_CONFIG_DIR", "JUPYTER_RUNTIME_DIR", "MPLCONFIGDIR",
    "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
    "VOILA_PREHEAT", "VOILA_BASE_URL", "VOILA_SERVER_URL", "VOILA_REQUEST_URL", "VOILA_APP_PORT",
}
browser_owner = ContextVar("palmer_browser_owner", default=None)


def render_https():
    return os.environ.get("RENDER_EXTERNAL_URL", "").startswith("https://")


class SessionKernelManager(AsyncMappingKernelManager):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.owners = {}
        self.booting = set()

    def reserve(self):
        live = set(self.list_kernel_ids())
        self.owners = {kernel: owner for kernel, owner in self.owners.items() if kernel in live}
        if len(self.owners) + len(self.booting) >= MAX_SESSIONS:
            return None
        lease = object()
        self.booting.add(lease)
        return lease

    async def start_kernel(self, *args, **kwargs):
        lease, owner = browser_owner.get()
        env = kwargs.get("env") or os.environ
        kwargs["env"] = {key: value for key, value in env.items() if key in KERNEL_ENV}
        kernel = await super().start_kernel(*args, **kwargs)
        self.owners[kernel] = owner
        self.booting.discard(lease)
        return kernel


class PublicNotebook(TornadoVoilaHandler):
    async def get(self):
        # Browser navigations ask for HTML. Keep generic uptime and deployment
        # probes from occupying a kernel before a visitor opens the application.
        if "text/html" not in self.request.headers.get("Accept", ""):
            self.set_header("Content-Type", "text/plain; charset=utf-8")
            self.finish("Palmer Penguins · Mở URL này bằng trình duyệt.\n")
            return
        lease = self.kernel_manager.reserve()
        if lease is None:
            self.set_status(503)
            self.set_header("Retry-After", "30")
            self.set_header("Cache-Control", "no-store")
            self.set_header("Content-Type", "text/plain; charset=utf-8")
            self.finish("Hai phiên Palmer Penguins đang hoạt động. Tải lại trang sau ít phút.")
            return
        owner = self.get_secure_cookie(COOKIE, max_age_days=1)
        if owner is None:
            owner = token_urlsafe(24).encode()
            self.set_secure_cookie(COOKIE, owner, httponly=True, samesite="Strict",
                                   secure=self.request.protocol == "https" or render_https())
        # Voilà sends this token with its page-unload shutdown beacon.
        _ = self.xsrf_token
        self.set_header("X-Frame-Options", "DENY")
        self.set_header("Referrer-Policy", "same-origin")
        token = browser_owner.set((lease, owner))
        try:
            await super().get()
        finally:
            browser_owner.reset(token)
            self.kernel_manager.booting.discard(lease)
            report_memory(self.log, len(self.kernel_manager.list_kernel_ids()))


class OwnKernel:
    async def prepare(self):
        kernel = self.path_kwargs["kernel_id"]
        owner = self.get_secure_cookie(COOKIE, max_age_days=1)
        if (owner is None or self.kernel_manager.owners.get(kernel) != owner
                or kernel not in self.kernel_manager):
            # Jupyter's error renderer requires authentication state from prepare().
            # Finish directly without entering its renderer or opening a channel.
            self.set_status(404)
            self.set_header("Content-Type", "text/plain; charset=utf-8")
            self.finish("Không tìm thấy phiên Palmer Penguins.\n")
            return
        await ensure_async(super().prepare())


class KernelStatus(OwnKernel, KernelHandler):
    SUPPORTED_METHODS = ("GET",)


class KernelChannel(OwnKernel, VoilaKernelWebsocketHandler):
    pass


class EndSession(OwnKernel, VoilaShutdownKernelHandler):
    SUPPORTED_METHODS = ("POST",)


class Health(RequestHandler):
    def get(self):
        self.set_header("Content-Type", "text/plain; charset=utf-8")
        if os.environ.get("PALMER_CACHE_SHA256"):
            self.set_header("X-Palmer-Cache-SHA256", os.environ["PALMER_CACHE_SHA256"])
        self.finish("ok\n")


def report_memory(log, sessions):
    limit_dir = Path("/sys/fs/cgroup")
    try:
        current, peak, limit = ((limit_dir / key).read_text().strip()
                                for key in ("memory.current", "memory.peak", "memory.max"))
    except OSError:
        return
    log.info("Palmer sessions=%s cgroup_memory_current_bytes=%s peak_bytes=%s limit_bytes=%s",
             sessions, current, peak, limit)


class CloudPresentation(Voila):
    def init_handlers(self):
        public = [(r"/healthz", Health)]
        kernel_handlers = {KernelHandler: KernelStatus, VoilaKernelWebsocketHandler: KernelChannel,
                           VoilaShutdownKernelHandler: EndSession}
        for path, handler, *options in super().init_handlers():
            if handler is TornadoVoilaHandler:
                public.append((r"/", PublicNotebook, *options))
            elif handler in kernel_handlers:
                # Voilà uses a broad segment for shutdown. Use the kernel UUID form for every route.
                if handler is VoilaShutdownKernelHandler:
                    path = r"/voila/api/shutdown/(?P<kernel_id>[0-9a-f-]{36})"
                public.append((path, kernel_handlers[handler], *options))
            elif path.startswith(PUBLIC_ASSETS):
                public.append((path, handler, *options))
        return public


def cloud_config():
    config = Config()
    config.VoilaConfiguration.multi_kernel_manager_class = SessionKernelManager
    config.VoilaConfiguration.allow_template_override = "NO"
    config.VoilaConfiguration.allow_theme_override = "NO"
    config.VoilaConfiguration.show_tracebacks = False
    config.VoilaConfiguration.preheat_kernel = False
    config.VoilaConfiguration.progressive_rendering = False
    config.MappingKernelManager.cull_idle_timeout = 300
    config.MappingKernelManager.cull_interval = 30
    config.MappingKernelManager.cull_busy = False
    config.MappingKernelManager.cull_connected = True
    config.CloudPresentation.tornado_settings = {
        "websocket_max_message_size": 1024 * 1024,
        "xsrf_cookie_kwargs": {"samesite": "Strict", "secure": render_https()},
    }
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    return config
