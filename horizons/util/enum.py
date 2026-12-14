from enum import Enum


def extend_enum(base, *keys, name=None):
    """Create a new enum with the members of `base` plus `keys`, preserving values."""
    members = {member.name: member.value for member in base}
    next_value = max(members.values(), default=-1) + 1
    for offset, key in enumerate(keys):
        if key in members:
            raise ValueError(f'{key!r} already in {base.__name__}')
        members[key] = next_value + offset
    return Enum(name or f'{base.__name__}Extended', members)
