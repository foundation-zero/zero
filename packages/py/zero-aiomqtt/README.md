# zero-aiomqtt

A reconnect loop for apps on aiomqtt 2.x, which has no automatic reconnect: an
`MqttError` ends the app. Delete this package once aiomqtt 3 is stable; its
`reconnect=True` does the same
([empicano/aiomqtt#287](https://github.com/empicano/aiomqtt/pull/287),
[Reconnection guide](https://github.com/empicano/aiomqtt/blob/main/docs/guides.md)).

```python
from zero_aiomqtt import Reconnector, new_client

reconnector = Reconnector()


async def session() -> None:
    async with new_client(settings.mqtt_host, port=settings.mqtt_port) as client:
        await client.subscribe("sensors/#")
        reconnector.mark_connected()
        async for message in client.messages:
            handle(message)


await reconnector.run(session)
```

- `run` runs the session again after an `aiomqtt.MqttError`, with exponential
  backoff capped at 30 s; `mark_connected` resets the backoff. Other errors
  and cancellation propagate; `run` returns when the session returns.
- Every pass builds new clients with `new_client`, which sets a 15 s
  keepalive and refuses `clean_session=False` and `clean_start=False`, so nothing queued during an
  outage is sent afterwards. A session
  with several clients opens them all in one pass and reconnects them together.
- A broker that keeps refusing the connection (a refused CONNACK, such as
  RabbitMQ's "not authorized" while it boots) for 90 s ends the process, with
  the refusal as the container's termination message. A broker that can't be
  reached is retried for as long as it takes (docs/adr/0001-dependency-outages.md).
- `connected` is true from `mark_connected` until the session fails; serve it
  from the app's own readiness endpoint.
