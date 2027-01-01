# ==================================================================================================================== #
#             _____           _ _               ____        _     _                                                    #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___| _ __ | |__ (_)_ __ __  __                                        #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | \___ \| '_ \| '_ \| | '_ \\ \/ /                                        #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_ ___) | |_) | | | | | | | |>  <                                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____/| .__/|_| |_|_|_| |_/_/\_\                                        #
# |_|    |___/                          |___/        |_|                                                               #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""
Resources shipped for :mod:`pyTooling.Sphinx`.

.. rubric:: Stylesheets

* :file:`pyTooling.css` - the styles the roles in :mod:`~pyTooling.Sphinx.Roles`, the dependency tables, the
  trees, the Unicode tables, the zoom boxes, the button of a drawing, the report tables of domain ``report`` and the
  icons behind external links need.
* :file:`ReadTheDocs.css` - the common look of documentations using the Read the Docs theme, which the configuration
  value ``pyTooling_ReadTheDocsStyle`` switches on.

.. rubric:: Scripts

* :file:`pyTooling.js` - copies a text into the clipboard, when a reader clicks a copy button.
* :file:`CopyCode.js` - adds a copy button to each code block. The configuration value ``pyTooling_CopyButtons``
  switches it off.
* :file:`ZoomBox.js` - zooms and moves the content of a zoom box (:mod:`~pyTooling.Sphinx.ZoomBox`).
* :file:`SaveDrawing.js` - saves a drawing (:class:`~pyTooling.Sphinx.Node.Drawing`) as SVG or PNG image, when a reader
  clicks its button.

.. rubric:: LaTeX Packages

* :file:`pyTooling.Sphinx.sty` - the commands LaTeX writes for the style roles ``:strike:`` and ``:underline:``, which
  draw their lines with package ``ulem``.

.. rubric:: Templates

* :file:`ClassReference.rst.jinja` - the Jinja template of a Python module's page, see
  :mod:`pyTooling.Sphinx.ClassReference`.

.. rubric:: Data Files

* :file:`GitHubEmoji.txt` - GitHub's emoji, their code points and shortcodes, which
  :class:`~pyTooling.Sphinx.GitHubMarkdown.GitHubMarkdown` converts. Generated from github/gemoji (MIT license,
  Copyright (c) 2019 GitHub, Inc.); its header names the version and holds the license text.
"""
