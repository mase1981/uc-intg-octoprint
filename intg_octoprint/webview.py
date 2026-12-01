"""
OctoPrint web view entity (Remote firmware 2.14.0+).

:copyright: (c) 2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

from ucapi import webview
from ucapi_framework import WebViewEntity

from intg_octoprint.config import OctoPrintConfig
from intg_octoprint.device import OctoPrintDevice


def create_webviews(device_config: OctoPrintConfig, device: OctoPrintDevice) -> list[WebViewEntity]:
    if not device_config.use_webview:
        return []
    scheme = "https" if device_config.ssl else "http"
    path = device_config.path if device_config.path.endswith("/") else f"{device_config.path}/"
    return [
        WebViewEntity(
            f"webview.{device_config.identifier}_ui",
            f"{device_config.name} Web UI",
            options={webview.Options.URL: f"{scheme}://{device_config.host}:{device_config.port}{path}"},
            icon="uc:printer",
        )
    ]
