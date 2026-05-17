"""
Page 2 — Home / Identification Entry
--------------------------------------
Shows two large buttons (Gallery, Camera) to start a plant identification.
No camera widget here — the camera only opens on /camera when explicitly tapped.

AppBar and NavigationBar (index=0) are set at page level in main.py.
"""

from collections.abc import Awaitable, Callable

import flet as ft


def build_home_view(
    *,
    on_gallery: Callable[[ft.ControlEvent], Awaitable[None]],
    on_camera: Callable[[ft.ControlEvent], Awaitable[None]],
) -> ft.View:
    """Build and return the home / identification entry view."""
    return ft.View(
        route="/home",
        padding=0,
        controls=[
            ft.SafeArea(
                expand=True,
                content=ft.Column(
                    expand=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                    controls=[
                        ft.Text(
                            "Touch to identify",
                            size=22,
                            weight=ft.FontWeight.W_300,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Container(height=40),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            vertical_alignment=ft.CrossAxisAlignment.END,
                            spacing=48,
                            controls=[
                                # ── Gallery (secondary, smaller) ──────────────────
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=10,
                                    controls=[
                                        ft.Container(
                                            width=76,
                                            height=76,
                                            border_radius=38,
                                            bgcolor=ft.Colors.SURFACE_CONTAINER,
                                            alignment=ft.Alignment.CENTER,
                                            on_click=on_gallery,
                                            content=ft.Icon(
                                                ft.Icons.PHOTO_LIBRARY_ROUNDED,
                                                size=36,
                                                color=ft.Colors.ON_SURFACE_VARIANT,
                                            ),
                                        ),
                                        ft.Text("Gallery", size=13),
                                    ],
                                ),
                                # ── Camera (primary, larger) ──────────────────────
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=10,
                                    controls=[
                                        ft.Container(
                                            width=104,
                                            height=104,
                                            border_radius=52,
                                            bgcolor=ft.Colors.GREEN_600,
                                            alignment=ft.Alignment.CENTER,
                                            on_click=on_camera,
                                            content=ft.Icon(
                                                ft.Icons.CAMERA_ALT_ROUNDED,
                                                size=52,
                                                color=ft.Colors.WHITE,
                                            ),
                                        ),
                                        ft.Text("Camera", size=13),
                                    ],
                                ),
                            ],
                        ),
                        ft.Container(height=60),
                    ],
                ),
            )
        ],
    )
