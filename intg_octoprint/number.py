"""
OctoPrint number entities (temperature targets, Remote firmware 2.14.0+).

:copyright: (c) 2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

import logging
from typing import Any

from ucapi import StatusCodes, number
from ucapi_framework import NumberEntity

from intg_octoprint.config import OctoPrintConfig
from intg_octoprint.device import OctoPrintDevice

_LOG = logging.getLogger(__name__)


class OctoPrintTargetNumber(NumberEntity):
    """Heater target temperature (0 switches the heater off)."""

    def __init__(
        self,
        device_config: OctoPrintConfig,
        device: OctoPrintDevice,
        key: str,
        label: str,
        maximum: int,
    ):
        self._device = device
        self._key = key
        self._maximum = maximum
        super().__init__(
            f"number.{device_config.identifier}_{key}_target",
            f"{device_config.name} {label} Target",
            [],
            {number.Attributes.STATE: number.States.UNKNOWN, number.Attributes.VALUE: None},
            device_class=number.DeviceClasses.TEMPERATURE,
            options={
                number.Options.MIN: 0,
                number.Options.MAX: maximum,
                number.Options.STEP: 5,
                number.Options.DECIMALS: 0,
                number.Options.DISPLAY_MODE: number.DisplayMode.SLIDER,
            },
            cmd_handler=self._handle_command,
        )
        self.subscribe_to_device(device)

    def _current(self) -> float | None:
        return self._device.bed_target if self._key == "bed" else self._device.tool_target

    async def sync_state(self) -> None:
        if not self._device.available:
            self.update({number.Attributes.STATE: number.States.UNAVAILABLE})
            return
        value = self._current()
        self.update(
            {
                number.Attributes.STATE: number.States.ON if value is not None else number.States.UNKNOWN,
                number.Attributes.VALUE: value,
            }
        )

    async def _handle_command(
        self, entity: Any, cmd_id: str, params: dict[str, Any] | None = None, *_args: Any
    ) -> StatusCodes:
        params = params or {}
        current = self._current() or 0
        try:
            step = float(params.get("step") or 5)
            if cmd_id == number.Commands.SET_VALUE and "value" in params:
                target = float(params["value"])
            elif cmd_id == number.Commands.INCREMENT:
                target = current + step
            elif cmd_id == number.Commands.DECREMENT:
                target = current - step
            else:
                return StatusCodes.NOT_IMPLEMENTED
        except (TypeError, ValueError):
            return StatusCodes.BAD_REQUEST
        target_int = max(0, min(self._maximum, round(target)))
        if self._key == "bed":
            success = await self._device.set_bed_temperature(target_int)
        else:
            success = await self._device.set_tool_temperature("tool0", target_int)
        if not success:
            return StatusCodes.SERVER_ERROR
        await self._device.refresh()
        return StatusCodes.OK


def create_numbers(device_config: OctoPrintConfig, device: OctoPrintDevice) -> list[OctoPrintTargetNumber]:
    return [
        OctoPrintTargetNumber(device_config, device, "bed", "Bed", 150),
        OctoPrintTargetNumber(device_config, device, "tool0", "Hotend", 300),
    ]
