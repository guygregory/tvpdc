"""Bake a continuous fine-grained road material for Cycles and the web atlas.

One texel spans about 2.8 mm on the approach road. The two maps share the
same stones. There are no stamped patches, cracks or straight joints.
"""
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

from palette import ROAD_SURFACE


def aggregate():
    rng = np.random.default_rng(20261227)
    n = 2048

    def field(radius):
        # Wrap the underlying noise before filtering, including the corners.
        a = rng.standard_normal((n, n), dtype=np.float32)
        if radius:
            a = gaussian_filter(a, radius, mode='wrap')
        return (a - a.mean()) / a.std()

    # Broken stone, fine grit and interstices in the bituminous binder.
    grain = field(0)
    chips = field(1.25) + .32 * field(.55)
    stone = np.tanh(1.8 * (chips - .2))
    mineral = field(1.9)
    grain_colour = 17 * grain + 20 * stone + 14 * mineral * (.65 + .35 * stone)
    # Very gentle variations in compaction, with no large distinct features.
    tone = 91.4 + grain_colour + 5 * field(4) + 2.6 * field(10) + 1.15 * field(26)
    warmth = 1.8 * field(1.65)
    rgb = np.stack((tone + 1.9 + warmth, tone + 1.2, tone - 4.1 - warmth), axis=2)

    # Use the same wrapped height field at half resolution. Raster rows
    # advance towards -Y in the OpenGL tangent frame.
    z = .68 * stone + .28 * grain + .26 * mineral
    z = z.reshape(n // 2, 2, n // 2, 2).mean(axis=(1, 3))
    x = np.roll(z, 1, axis=1) - np.roll(z, -1, axis=1)
    y = np.roll(z, -1, axis=0) - np.roll(z, 1, axis=0)
    normal = np.stack((x, y, np.full_like(x, 4.4)), axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    return rgb, (normal + 1) * 127.5


def bake():
    directory = Path(__file__).resolve().parents[1] / 'Assets' / 'Surfaces'
    for suffix, values in zip(('_diff_2k', '_nor_gl_1k'), aggregate()):
        path = directory / (ROAD_SURFACE + suffix + '.jpg')
        bgr = np.clip(np.rint(values[:, :, ::-1]), 0, 255).astype(np.uint8)
        # Keep both slope components at full resolution.
        if not cv2.imwrite(str(path), bgr, [cv2.IMWRITE_JPEG_QUALITY, 96,
                                           cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
                                           cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]):
            raise OSError(path)


if __name__ == '__main__':
    bake()
