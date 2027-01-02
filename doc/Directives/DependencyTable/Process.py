# Copyright 2027-2027 Patrick Lehmann - Boetzingen, Germany
# SPDX-License-Identifier: Apache-2.0
"""Drawing of the documentation: the way from the requirements to the rows of a ``dependency-table``."""
from typing                        import Optional as Nullable, Sequence

from pyTooling.Cartesian2D         import Point2D
from pyTooling.Cartesian2D.Drawing import ArrowMarker, CurrentColor, Fill, Font, LineSegment2D, LineStyle, RGBAColor, \
                                          Rectangle, Stroke, Text, TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection

INK =       Fill(CurrentColor())
LINE =      Stroke(1, CurrentColor())
DASHED =    Stroke(1, CurrentColor(), LineStyle.Dashed)
ARROW =     ArrowMarker(7, 5)
TITLE =     Font("sans-serif", 11, bold=True)
NAME =      Font("monospace", 10)

INPUT =     Fill(RGBAColor(230, 150, 30, 0.25))
STEP =      Fill(RGBAColor(70, 130, 180, 0.35))
LIBRARY =   Fill(RGBAColor(60, 160, 90, 0.25))

# left side and width of each column
INPUTS =    (10, 236)
STEPS =     (280, 236)
LIBRARIES = (550, 180)
WIDTH =     740

LINE_HEIGHT = 12  # of one name
PADDING =     8   # above and below the texts of a box
GAP =         18  # between two rows, and between the last row and the frame

PHASES = (
	("conf.py is read", (
		(
			("pyTooling_Dependency_PackageOverrides", ),
			"Combine the license overrides",
			"prepareEntrypoints()",
			("LicenseOverrides", )
		),
		(
			("pyTooling_Dependency_Requirements", "pyTooling_ProjectRoot"),
			"Read the files of the entrypoints",
			"Entrypoint",
			("RequirementsFile", "PyProjectFile")
		)
	)),
	("Each dependency-table is read", (
		(
			("<entrypoint>", ),
			"Find the entrypoint",
			"DependencyTable",
			("Resolver, if the", "entrypoint is a package")
		),
		(
			(":depth:", "pyTooling_Dependency_IndexURL", "pyTooling_Dependency_APIURL"),
			"Resolve the requirements",
			"DependencyCollector",
			("Resolver", "PythonPackageIndex")
		),
		(
			(":duplicates:", ":duplicate-match:"),
			"Find the duplicates",
			"DependencyTable",
			("Resolution", "ResolvedRequirement")
		),
		(
			(":simplified-versions:", ":version-format:", ":dependency-format:", ":caption:"),
			"Create the rows",
			"DependencyTable",
			("Project, Release", "LicenseExpression")
		)
	)),
	("The build ends", (
		(
			(),
			"Report time and unknown licenses",
			"DependencyCollector",
			()
		),
	))
)


def drawProcess() -> Canvas2D:
	"""
	Draw the steps from the configuration to the table: what a step reads on its left, what it uses of pyTooling on its
	right, and a frame around the steps done at the same time.

	:returns: The canvas holding the drawing.
	"""
	canvas = Canvas2D(YAxisDirection.Down)

	def box(column: tuple[float, float], top: float, height: float, fill: Nullable[Fill], stroke: Stroke) -> None:
		"""
		Nested function drawing a rectangle.

		:param column: Left side and width.
		:param top:    Upper side.
		:param height: Height.
		:param fill:   Area, or ``None``.
		:param stroke: Outline.
		"""
		left, width = column
		Rectangle(
			Point2D(left, top), Point2D(left + width, top), Point2D(left + width, top + height), Point2D(left, top + height),
			stroke=stroke, fill=fill, parent=canvas
		)

	def names(column: tuple[float, float], middle: float, texts: Sequence[str], fill: Fill) -> None:
		"""
		Nested function drawing a box of names.

		:param column: Left side and width.
		:param middle: Vertical middle.
		:param texts:  The names, one per line.
		:param fill:   Area.
		"""
		height = len(texts) * LINE_HEIGHT + 2 * PADDING
		box(column, middle - height / 2, height, fill, LINE)
		for index, text in enumerate(texts):
			Text(
				Point2D(column[0] + column[1] / 2, middle + (index - (len(texts) - 1) / 2) * LINE_HEIGHT),
				text,
				font=NAME, fill=INK, alignment=TextAlignment.Center, anchor=VerticalAnchor.Middle, parent=canvas
			)

	def arrow(startX: float, startY: float, endX: float, endY: float) -> None:
		"""
		Nested function drawing an arrow.

		:param startX: X-coordinate of the start.
		:param startY: Y-coordinate of the start.
		:param endX:   X-coordinate of the tip.
		:param endY:   Y-coordinate of the tip.
		"""
		LineSegment2D(Point2D(startX, startY), Point2D(endX, endY), stroke=LINE, endMarker=ARROW, parent=canvas)

	stepLeft, stepWidth = STEPS
	stepHeight =          2 * LINE_HEIGHT + 2 * PADDING + 2
	center =              stepLeft + stepWidth / 2
	previous =            None
	y =                   0
	for phase, steps in PHASES:
		frameTop = y
		Text(Point2D(10, y + 15), phase, font=TITLE, fill=INK, parent=canvas)

		y += 26
		for inputs, title, name, libraries in steps:
			height = max(stepHeight, max(len(inputs), len(libraries)) * LINE_HEIGHT + 2 * PADDING)
			middle = y + height / 2
			top =    middle - stepHeight / 2

			box(STEPS, top, stepHeight, STEP, LINE)
			for offset, text, font in ((-7, title, TITLE), (8, name, NAME)):
				Text(
					Point2D(center, middle + offset),
					text,
					font=font, fill=INK, alignment=TextAlignment.Center, anchor=VerticalAnchor.Middle, parent=canvas
				)

			if len(inputs) > 0:
				names(INPUTS, middle, inputs, INPUT)
				arrow(sum(INPUTS), middle, stepLeft, middle)

			if len(libraries) > 0:
				names(LIBRARIES, middle, libraries, LIBRARY)
				arrow(stepLeft + stepWidth, middle, LIBRARIES[0], middle)

			if previous is not None:
				arrow(center, previous, center, top)

			previous = top + stepHeight
			y +=       height + GAP

		box((0, WIDTH), frameTop, y - frameTop, None, DASHED)
		y += 12

	return canvas
