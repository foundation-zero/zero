import re
from pathlib import Path

import polars as pl

from zero_data.io_list.extra_topics import EXTRA_TOPICS
from zero_data.io_list.managed_topics import (
    COMPONENTS,
    COMPONENTS_BY_KIND,
    ComponentType,
)
from zero_data.io_list.types import IOResult, IOTopic, IOValue
from zero_data.vector_gen.marpower import COMPONENT_TYPE_TABLE, MarpowerVectorGenerator


def test_every_managed_component_type_has_a_table():
    spec_only = {topic.component for topic in EXTRA_TOPICS}
    # Vector names the tables of the systems whose addresses name the kind itself.
    named_by_vector = set(COMPONENTS_BY_KIND.values()) - set(COMPONENTS.values())

    assert set(COMPONENT_TYPE_TABLE) == set(ComponentType) - spec_only - named_by_vector


def generated_grouped_topics(tmp_path: Path, topics: list[str]) -> list[str]:
    (tmp_path / "processing").mkdir()
    fields = [IOValue("Value", "REAL")]
    io_result = IOResult(pl.DataFrame(), [IOTopic(topic, fields) for topic in topics])

    MarpowerVectorGenerator(tmp_path).generate(io_result)

    consts = (tmp_path / "processing/process_0_consts.vrl").read_text()
    grouped = consts.split("grouped_topics = [", 1)[1].split("]", 1)[0]
    return re.findall(r'"([^"]+)"', grouped)


def test_groups_topics_that_share_their_fields(tmp_path: Path):
    grouped_topics = generated_grouped_topics(
        tmp_path,
        ["marpower/550000-navigation-lights/a", "marpower/550000-navigation-lights/b"],
    )

    assert "marpower/550000-navigation-lights/" in grouped_topics


def test_leaves_topics_on_the_convention_to_vector(tmp_path: Path):
    grouped_topics = generated_grouped_topics(
        tmp_path, ["marpower/45-dc-24v/breaker/a", "marpower/45-dc-24v/breaker/b"]
    )

    assert not [topic for topic in grouped_topics if topic.startswith("marpower/45-")]


def test_keeps_the_root_of_a_group(tmp_path: Path):
    grouped_topics = generated_grouped_topics(
        tmp_path, ["termodinamica/heat-pump/a", "termodinamica/heat-pump/b"]
    )

    assert "termodinamica/heat-pump/" in grouped_topics
    assert "marpower/heat-pump/" not in grouped_topics
