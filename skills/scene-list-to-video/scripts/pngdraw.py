#!/usr/bin/env python3
"""A tiny PNG painter (standard library only), used by the demo and the selftest.

Shapes are drawn with soft edges into an RGBA buffer. This is not a drawing
library; it only has what the sample pictures need.
"""
import struct
import zlib


class Canvas:
    def __init__(self, width, height, colour=(0, 0, 0, 0)):
        self.w, self.h = width, height
        self.data = bytearray(bytes(colour) * (width * height))

    def _blend(self, x, y, colour, cover):
        r, g, b, a = colour
        a = a * cover / 255
        if a <= 0:
            return
        i = (y * self.w + x) * 4
        under = self.data[i + 3] / 255
        out = a + under * (1 - a)
        for c, value in enumerate((r, g, b)):
            self.data[i + c] = int(round((value * a + self.data[i + c] * under * (1 - a)) / out))
        self.data[i + 3] = int(round(out * 255))

    def gradient(self, top, bottom):
        for y in range(self.h):
            f = y / max(1, self.h - 1)
            row = bytes([int(top[c] + (bottom[c] - top[c]) * f) for c in range(3)] + [255])
            self.data[y * self.w * 4:(y + 1) * self.w * 4] = row * self.w

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(max(0, int(cy - ry - 1)), min(self.h, int(cy + ry + 2))):
            for x in range(max(0, int(cx - rx - 1)), min(self.w, int(cx + rx + 2))):
                d = (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) ** 0.5
                self._blend(x, y, colour, max(0.0, min(1.0, (1 - d) * min(rx, ry) + 0.5)))

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            for x in range(max(0, int(x0)), min(self.w, int(x1))):
                self._blend(x, y, colour, 1.0)

    def line(self, x0, y0, x1, y1, thickness, colour):
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy or 1
        half = thickness / 2
        for y in range(max(0, int(min(y0, y1) - thickness)), min(self.h, int(max(y0, y1) + thickness + 1))):
            for x in range(max(0, int(min(x0, x1) - thickness)), min(self.w, int(max(x0, x1) + thickness + 1))):
                t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
                d = ((x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2) ** 0.5
                self._blend(x, y, colour, max(0.0, min(1.0, half - d + 0.5)))

    def save(self, path):
        def chunk(tag, body):
            return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

        rows = b"".join(b"\x00" + bytes(self.data[y * self.w * 4:(y + 1) * self.w * 4]) for y in range(self.h))
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
