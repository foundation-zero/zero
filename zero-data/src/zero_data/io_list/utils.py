from itertools import groupby

import structlog

from zero_data.io_list.types import IOTopic

logger = structlog.stdlib.get_logger(__name__)

_NESTED_TOPIC_PARTS = 3


def detect_same_format(
    topics: list[IOTopic],
) -> tuple[list[IOTopic], list[IOTopic], list[IOTopic]]:
    """Detect topics with the same format and group them into a wildcard."""
    nested_topics = [
        topic for topic in topics if len(topic.topic.split("/")) >= _NESTED_TOPIC_PARTS
    ]
    unnested_topics = [
        topic for topic in topics if len(topic.topic.split("/")) < _NESTED_TOPIC_PARTS
    ]

    def _nesting(topic: IOTopic) -> list[str]:
        """Extract the nesting from the topic."""
        return topic.topic.split("/")[:-1]

    sorted_topics = sorted(nested_topics, key=_nesting)
    grouped = groupby(sorted_topics, key=_nesting)
    squashed_topics = []
    unsquashed_topics: list[IOTopic] = []
    for nest, group in grouped:
        list_of_group = list(group)
        if len(list_of_group) > 1:
            # Check if all topics in the group have the same format
            if all(
                set(topic.fields) == set(list_of_group[0].fields)
                for topic in list_of_group
            ):
                logger.info("Generating single table for nesting", nesting=nest)
                squashed_topics.append(
                    IOTopic(
                        topic="/".join([*nest, "#"]),
                        fields=list_of_group[0].fields,
                    )
                )
            else:
                logger.warning(
                    "Different formats found in nesting, generating separate tables",
                    nesting=nest,
                )
                unsquashed_topics.extend(list_of_group)
        else:
            unsquashed_topics.append(list_of_group[0])
    return unnested_topics, squashed_topics, unsquashed_topics
