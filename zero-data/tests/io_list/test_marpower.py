from pathlib import Path

from zero_data.io_list import read_io_list

expected_io_columns = [
    "device",
    "tag",
    "yard_tag",
    "target_type",
    "terminal",
    "cabinet",
    "system",
    "description",
    "unit",
    "precision",
    "data_type",
    "mqtt_topic",
    "mqtt_json_path",
]


def test_marpower_amcs_io_excel():
    marpower_io_result = read_io_list(
        [(Path(__file__).parent / "../../io_lists/io-list ~ help ~ totals.xlsx")],
        "marpower",
    )
    assert marpower_io_result.io_list.shape == (18117, 13)
    assert marpower_io_result.io_list.columns == expected_io_columns
    assert len(marpower_io_result.topics) == 902


def test_marpower_yard_tag_corrections():
    io_list = read_io_list(
        [(Path(__file__).parent / "../../io_lists/io-list ~ help ~ totals.xlsx")],
        "marpower",
    ).io_list
    yard_tags = dict(io_list.select("tag", "yard_tag").iter_rows())
    assert yard_tags["COLDWATER_CAPTAINS_CABIN_FLOW"] == "25001037_12"
    assert yard_tags["COLDWATER_CREW_CABIN_PS_MID_FLOW"] == "25001037_6"
    assert yard_tags["COLDWATER_CREW_CABIN_SB_FWD_FLOW"] == "25001037_4"
    assert yard_tags["HOTWATER_CREW_CABIN_SB_AFT_FLOW"] == "25001037_11"
    assert yard_tags["HOTWATER_CREW_CABIN_SB_MID_FLOW"] == "25001037_9"
    assert yard_tags["GreyWaterFwd_Volume"] == "34001025-04"
    assert yard_tags["Sludge_Volume"] == "34001025-03"
