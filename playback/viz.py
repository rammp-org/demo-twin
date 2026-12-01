"""Append the VIZ1 stage channels to the chair and twin camera recording."""
from mcap.reader import make_reader
from rosbags.typesys import Stores, get_typestore, get_types_from_msg

HOUR_NS = 3_600_000_000_000


def align_sidecar(recording, path, bag):
    with path.open("rb") as stream:
        source = make_reader(stream)
        stats = source.get_summary().statistics
        # The archived VIZ1 exporter interpreted the chair's console as EST.
        # The sqlite recordings are stamped on the same wall-clock hour as the
        # run names. Preserve subsecond offsets and check the shifted interval.
        hours = round((bag.start_time - stats.message_start_time) / HOUR_NS)
        offset = hours * HOUR_NS
        start = stats.message_start_time + offset
        if not bag.start_time - 15e9 < start < bag.end_time:
            raise ValueError(f"VIZ1 sidecar starts outside recording clock: {path}")
        types = get_typestore(Stores.EMPTY)
        registered = set()
        for schema, channel, message in source.iter_messages():
            if not channel.topic.startswith("/fridge/stage/"):
                continue
            raw = message.data
            if offset and schema.name in ("sensor_msgs/msg/CompressedImage", "visualization_msgs/msg/MarkerArray"):
                if schema.name not in registered:
                    types.register(get_types_from_msg(schema.data.decode(), schema.name))
                    registered.add(schema.name)
                value = types.deserialize_cdr(raw, schema.name)
                headers = [marker.header for marker in value.markers] if hasattr(value, "markers") else [value.header]
                for header in headers:
                    if header.stamp.sec:
                        header.stamp.sec += hours * 3600
                raw = types.serialize_cdr(value, schema.name)
            recording.add(channel.topic, schema.name, message.log_time + offset, raw=raw, schema=schema)
        print(f"VIZ1 stages: {path.name}, clock adjustment {hours:+d} h")
