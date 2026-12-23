from asyncio import TaskGroup

from thrs.orchestration.comms import MqttConnector
from thrs.runtime.loop import Loop
from thrs.runtime.runners.base import Runner


class Runtime[R: Runner]:
    def __init__(
        self,
        loop: Loop[R],
        runner: R,
        connector: MqttConnector,
    ) -> None:
        self._loop = loop
        self._runner = runner
        self._connector = connector

    async def start(self) -> None:
        """Run the MQTT connector and the loop that ticks the runner."""
        async with TaskGroup() as tg:
            tg.create_task(await self._connector.run())

            tg.create_task(self._loop.loop(self._runner))
