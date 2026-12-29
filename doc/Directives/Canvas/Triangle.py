# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
# SPDX-License-Identifier: Apache-2.0
"""Example of the documentation: a triangle, which directive ``pytooling:canvas`` draws with option ``:file:``."""
from pyTooling.Cartesian2D         import Point2D
from pyTooling.Cartesian2D.Drawing import CurrentColor, Fill, RGBAColor, Stroke, Triangle

triangle = Triangle(
	Point2D(0, 0), Point2D(160, 0), Point2D(50, 100),
	stroke=Stroke(1.5, CurrentColor()),
	fill=Fill(RGBAColor(255, 235, 205))
)
