import argparse
import asyncio
import contextlib
from argparse import Namespace
from datetime import UTC, datetime
from pathlib import Path

import aiomqtt

TEST_TOPIC = "robustness_test_topic"
RECONNECT_INTERVAL = 0.1
"""
Test script that allows to test robustness of the mqtt client.
Run two instances of the script with producer and consumer modes.
Then kill broker pods, or k8s nodes to see the impact on the clients.

Get mqtt broker that client is connected to:
vmq-admin session show --client_id --node --topic --topic=robustness_test_topic
"""


async def producer(host: str, port: int) -> None:
    message_number = 0
    client = aiomqtt.Client(host, port=port, identifier="test_client_producer")
    disconnected_time = None
    while True:
        try:
            async with client:
                while True:
                    await client.publish(TEST_TOPIC, payload=message_number, qos=2)
                    print(f"Published #{message_number}")
                    if disconnected_time is not None:
                        print(
                            f"Reconnected after {datetime.now(UTC) - disconnected_time}"
                        )
                        disconnected_time = None
                    message_number += 1

                    await asyncio.sleep(1)
        except aiomqtt.MqttError:
            disconnected_time = datetime.now(UTC)
            await asyncio.sleep(RECONNECT_INTERVAL)


async def consumer(host: str, port: int) -> None:
    message_number = None
    client = aiomqtt.Client(
        host, port=port, clean_session=False, identifier="test_client_consumer"
    )
    disconnected_time = None
    async with client:
        await client.subscribe(TEST_TOPIC, qos=2)
    while True:
        try:
            async with client:
                async for message in client.messages:
                    if disconnected_time is not None:
                        print(
                            f"Reconnected after {datetime.now(UTC) - disconnected_time}"
                        )
                        disconnected_time = None
                    this_number = int(message.payload)
                    if message_number is None or message_number + 1 == this_number:
                        print(f"Received and matched #{this_number}")
                        message_number = this_number
                    else:
                        print(
                            f"-------Message missed: Expected: {message_number + 1} Got: {message.payload!s}"
                        )
                        message_number = this_number
        except aiomqtt.MqttError:
            disconnected_time = datetime.now(UTC)
            await asyncio.sleep(RECONNECT_INTERVAL)


async def export_topics(host: str, port: int) -> None:
    topics = {}
    out_dir = Path("data")
    client = aiomqtt.Client(
        host, port=port, clean_session=False, identifier="test_list_topics"
    )
    async with client:
        await client.subscribe("#", qos=0)
        print("Subscribed")
    while True:
        try:
            async with client:
                async for message in client.messages:
                    topic = str(message.topic).split("/")
                    directory = topic[:-1]
                    file_name = f"{topic[-1]}.json"
                    if message.topic not in topics:
                        topics[message.topic] = 0
                        (out_dir / Path(*directory)).mkdir(parents=True, exist_ok=True)
                        payload = (
                            message.payload if type(message.payload) is bytes else b""
                        )
                        await asyncio.to_thread(
                            (out_dir / Path(*directory) / file_name).write_bytes,
                            payload,
                        )
        except aiomqtt.MqttError as e:
            print(f"Disconnected ({e})")
            await asyncio.sleep(RECONNECT_INTERVAL)


def parse_args() -> Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", type=str, choices=["producer", "consumer", "list_topics"]
    )
    parser.add_argument("--host", type=str, default="localhost")
    parser.add_argument("--port", type=int, default=1883)
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    if args.mode == "producer":
        await producer(args.host, args.port)
    elif args.mode == "consumer":
        await consumer(args.host, args.port)
    elif args.mode == "list_topics":
        await export_topics(args.host, args.port)


if __name__ == "__main__":
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(main())
