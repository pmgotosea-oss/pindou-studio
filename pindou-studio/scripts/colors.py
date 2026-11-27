"""sRGB/D65 colour conversion and CIEDE2000 (standard mathematical formulae)."""
import numpy as np


def rgb_to_lab(rgb):
    rgb = np.asarray(rgb, dtype=np.float64) / 255.0
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    xyz = linear @ np.array([[0.4124564, 0.3575761, 0.1804375],
                             [0.2126729, 0.7151522, 0.0721750],
                             [0.0193339, 0.1191920, 0.9503041]]).T
    xyz /= [0.95047, 1.0, 1.08883]
    d = 6 / 29
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4 / 29)
    return np.stack((116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])), axis=-1)


def delta_e(a, b):
    """Broadcastable CIEDE2000; kL=kC=kH=1. Accepts Lab vectors."""
    a, b = np.asarray(a), np.asarray(b)
    l1, a1, b1 = np.moveaxis(a, -1, 0)
    l2, a2, b2 = np.moveaxis(b, -1, 0)
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    cm = (c1 + c2) / 2
    g = 0.5 * (1 - np.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7)))
    ap1, ap2 = (1 + g) * a1, (1 + g) * a2
    cp1, cp2 = np.hypot(ap1, b1), np.hypot(ap2, b2)
    h1, h2 = np.degrees(np.arctan2(b1, ap1)) % 360, np.degrees(np.arctan2(b2, ap2)) % 360
    both = cp1 * cp2 != 0
    dh = h2 - h1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(both, dh, 0)
    dl, dc = l2 - l1, cp2 - cp1
    dh_term = 2 * np.sqrt(cp1 * cp2) * np.sin(np.radians(dh / 2))
    lm, cpm = (l1 + l2) / 2, (cp1 + cp2) / 2
    hm = np.where(np.abs(h1 - h2) <= 180, (h1 + h2) / 2,
                  np.where(h1 + h2 < 360, (h1 + h2 + 360) / 2, (h1 + h2 - 360) / 2))
    hm = np.where(both, hm, h1 + h2)
    rad = np.radians(hm)
    t = 1 - 0.17 * np.cos(rad - np.radians(30)) + 0.24 * np.cos(2 * rad) + 0.32 * np.cos(3 * rad + np.radians(6)) - 0.20 * np.cos(4 * rad - np.radians(63))
    sl = 1 + 0.015 * (lm - 50) ** 2 / np.sqrt(20 + (lm - 50) ** 2)
    sc, sh = 1 + 0.045 * cpm, 1 + 0.015 * cpm * t
    rt = -2 * np.sqrt(cpm ** 7 / (cpm ** 7 + 25 ** 7)) * np.sin(np.radians(60 * np.exp(-((hm - 275) / 25) ** 2)))
    return np.sqrt(np.maximum(0, (dl / sl) ** 2 + (dc / sc) ** 2 + (dh_term / sh) ** 2 + rt * dc / sc * dh_term / sh))


def distances(a, b):
    # Bound intermediate allocations even for the largest supported grid.
    return np.concatenate([delta_e(a[i:i + 256, None, :], b[None, :, :])
                           for i in range(0, len(a), 256)], axis=0)


def map_colors(rgb, palette_rgb, budget):
    """Choose a palette subset by weighted error reduction, then refine medoids.

    All pixels contribute to the objective. A rare contrasting accent can survive
    when keeping only the most common palette colours would delete it.
    """
    unique, inverse, weights = np.unique(rgb, axis=0, return_inverse=True, return_counts=True)
    cost = distances(rgb_to_lab(unique), rgb_to_lab(palette_rgb)) ** 2
    nearest = cost.argmin(axis=1)
    used = np.unique(nearest)
    if len(used) <= budget:
        return nearest[inverse]
    # Greedy weighted facility-location selection; deterministic, no random seed.
    best_first = int((cost * weights[:, None]).sum(axis=0).argmin())
    selected = [best_first]
    current = cost[:, best_first]
    while len(selected) < budget:
        gains = (np.maximum(current[:, None] - cost, 0) * weights[:, None]).sum(axis=0)
        gains[selected] = -1
        choice = int(gains.argmax())
        if gains[choice] <= 1e-9:
            break
        selected.append(choice)
        current = np.minimum(current, cost[:, choice])
    # Refine each selected real bead colour against the pixels assigned to it.
    for _ in range(6):
        assignment = cost[:, selected].argmin(axis=1)
        updated = []
        for j, old in enumerate(selected):
            members = assignment == j
            if np.any(members):
                updated.append(int((cost[members] * weights[members, None]).sum(axis=0).argmin()))
            else:
                updated.append(old)
        updated = list(dict.fromkeys(updated))
        if updated == selected:
            break
        selected = updated
    return np.array(selected)[cost[:, selected].argmin(axis=1)][inverse]
