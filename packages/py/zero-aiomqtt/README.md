# zero-aiomqtt

A reconnecting stand-in for `aiomqtt.Client` 2.x, which has no automatic
reconnect: an `MqttError` ends the app. Apps change their import and keep the
rest. Delete this package once aiomqtt 3 is stable; its `Client(reconnect=True)`
does the same
([empicano/aiomqtt#287](https://github.com/empicano/aiomqtt/pull/287),
[Reconnection guide](https://github.com/empicano/aiomqtt/blob/main/docs/guides.md)).

```python
from zero_aiomqtt import Client

async with Client(settings.mqtt_host, port=settings.mqtt_port) as client:
    await client.subscribe("sensors/#", qos=1)
    async for message in client.messages:
        handle(message)
```

- `async with` returns at once, also with the broker down, and keeps a
  connection up in the background: after an `aiomqtt.MqttError` it reconnects
  with exponential backoff from 1 s, capped at 30 s.
- Subscriptions are remembered and sent again on every connect; `messages`
  carries on across reconnects.
- `publish` raises `aiomqtt.MqttError` while disconnected, as aiomqtt v3
  does; the app decides whether to drop or retry. The keepalive is 15 s.
- A `publish` that times out drops the connection and reconnects. A broker
  that stopped answering without closing the connection (node or network
  loss) then fails the next publishes at once, not each after its timeout,
  and `connected` turns false without waiting up to two keepalives.
- `connected` says whether the client is connected; serve it from the app's
  own readiness endpoint.
- A broker that keeps refusing the connection (a refused CONNACK, such as
  RabbitMQ's "not authorized" while it boots) for 90 s ends the process, with
  the refusal as the container's termination message. A broker that can't be
  reached is retried for as long as it takes (docs/adr/0001-dependency-outages.md).
- Any other error in the background ends the client: `messages`, `publish`,
  `subscribe` and leaving `async with` raise it.

Differences from aiomqtt 3:

- `subscribe` while disconnected, or when the send fails, is remembered and
  returns `None`; aiomqtt 3 raises.
- `publish` while disconnected raises `MqttError`; aiomqtt 3 raises `ConnectError`.
- A `publish` that times out drops the connection; aiomqtt keeps it.
- `messages` is an attribute, as in aiomqtt 2; in aiomqtt 3 it is a method.
