def project(point, plane):
    x, y, z = point
    return {"XY": (x, y), "XZ": (x, z), "YZ": (y, z)}[plane]


def decimate(points, limit=5000):
    if len(points) <= limit:
        return points
    # Keep motion transitions and geometric extrema even when thinning a long path.
    keep = {0, len(points) - 1}
    for i, point in enumerate(points):
        if i and points[i - 1].motion_kind != point.motion_kind:
            keep.update((i - 1, i))
        if 0 < i < len(points) - 1:
            for axis in range(3):
                before = points[i].from_xyz_steps[axis] - points[i - 1].from_xyz_steps[axis]
                after = points[i + 1].to_xyz_steps[axis] - points[i].to_xyz_steps[axis]
                if before * after < 0:
                    keep.add(i)
    stride = max(1, len(points) // max(1, limit - len(keep)))
    keep.update(range(0, len(points), stride))
    return tuple(points[i] for i in sorted(keep))


def append_or_merge(path, segment):
    """Append a segment, coalescing collinear contiguous segments of same provenance."""
    if path:
        previous = path[-1]
        if (previous.to_xyz_steps == segment.from_xyz_steps
                and previous.motion_kind == segment.motion_kind
                and previous.provenance == segment.provenance
                and previous.source_program == segment.source_program
                and previous.source_line == segment.source_line):
            a = tuple(previous.to_xyz_steps[i] - previous.from_xyz_steps[i] for i in range(3))
            b = tuple(segment.to_xyz_steps[i] - segment.from_xyz_steps[i] for i in range(3))
            if all(a[i] * b[j] == a[j] * b[i] for i in range(3) for j in range(i + 1, 3)) and sum(a[i] * b[i] for i in range(3)) >= 0:
                from dataclasses import replace
                path[-1] = replace(previous, to_xyz_steps=segment.to_xyz_steps)
                return
    path.append(segment)
