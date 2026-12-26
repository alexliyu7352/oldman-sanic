from ..base import Extension
from .cors import add_cors
from .methods import add_auto_trace, add_http_methods


class HTTPExtension(Extension):
    name = "http"

    def startup(self, _) -> None:
        self.all_methods: bool = self.config.HTTP_ALL_METHODS
        self.auto_trace: bool = self.config.HTTP_AUTO_TRACE
        self.cors: bool = self.config.CORS

        if self.all_methods:
            add_http_methods(self.app, ["CONNECT", "TRACE"])

        if self.auto_trace:
            add_auto_trace(self.app)

        if self.cors:
            self.finalize_cors = add_cors(self.app)
