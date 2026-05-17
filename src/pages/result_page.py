"""
Page 5 — Identification Result
--------------------------------
Displays the plant identification result in both English and Chinese.

All result controls are created once in main.py and updated there after
analysis completes. This view is purely a layout template.

AppBar and NavigationBar (index=2) are set at page level in main.py.
"""

from collections.abc import Awaitable, Callable

import flet as ft


def build_result_view(
    *,
    result_image: ft.Image,           # Thumbnail of the analyzed plant photo
    result_name: ft.Text,             # Identified plant name in English
    result_name_zh: ft.Text,          # Identified plant name in Chinese
    result_confidence: ft.Container,  # Confidence badge (e.g. "87%")
    result_summary: ft.Text,          # English description from the model
    result_summary_zh: ft.Text,       # Chinese description from the model
    result_tips: ft.Column,           # English care tips list
    result_tips_zh: ft.Column,        # Chinese care tips list
    on_new_photo: Callable[[ft.ControlEvent], Awaitable[None]],
) -> ft.View:
    """Build and return the bilingual result display view."""
    return ft.View(
        route="/result",
        scroll=ft.ScrollMode.AUTO,
        controls=[
            ft.SafeArea(
                content=ft.Container(
                    padding=16,
                    content=ft.Column(
                        spacing=14,
                        controls=[
                            # Photo the user submitted for analysis
                            ft.Container(
                                bgcolor=ft.Colors.GREY_100,
                                border_radius=12,
                                padding=8,
                                content=result_image,
                            ),

                            # Plant name (English) + confidence badge
                            ft.Row(
                                controls=[result_name, result_confidence],
                                wrap=True,
                            ),

                            # ── English Section ────────────────────────────────
                            ft.Text(
                                "Summary",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                            ),
                            result_summary,
                            ft.Text(
                                "Care Tips",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                            ),
                            result_tips,

                            ft.Divider(height=24),

                            # ── Chinese Section (中文部分) ────────────────────────
                            ft.Text(
                                "中文名",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                            ),
                            result_name_zh,
                            ft.Text(
                                "简介",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                            ),
                            result_summary_zh,
                            ft.Text(
                                "护理建议",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                            ),
                            result_tips_zh,

                            ft.Divider(height=24),

                            # Re-identify action
                            ft.FilledButton(
                                content="Identify Another Plant",
                                icon=ft.Icons.CAMERA_ALT,
                                on_click=on_new_photo,
                            ),
                        ],
                    ),
                )
            )
        ],
    )
