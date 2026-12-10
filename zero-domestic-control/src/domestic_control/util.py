from collections.abc import Mapping


def invert_dict[K, V](mapping: Mapping[K, V]) -> dict[V, K]:
    return {v: k for k, v in mapping.items()}
