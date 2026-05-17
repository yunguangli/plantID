"""
Page 3 — Camera Capture
------------------------
Full-screen camera viewfinder with controls at the bottom.
AppBar (with back→home button) is set at page level in main.py.
No NavigationBar on this page (full-screen capture experience).

After a photo is captured, main.py stores the bytes and navigates to /preview.
"""

import flet as ft
import flet_camera as fc


def build_camera_view(
    *,
    camera: fc.Camera,                # Live preview widget (created once in main.py)
    camera_selector: ft.Dropdown,    # Front / back camera picker
    camera_status: ft.Text,          # e.g. "Camera ready." / "Capturing..."
    take_photo_btn: ft.FilledButton,  # Disabled until camera is initialized
) -> ft.View:
    """Build and return the full-screen camera capture view."""
    return ft.View(
        route="/camera",
        padding=0,
        controls=[
            ft.Column(
                expand=True,
                spacing=0,
                controls=[
                    # Camera preview fills all available space
                    ft.Container(
                        expand=True,
                        bgcolor=ft.Colors.BLACK,
                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        content=camera,
                    ),
                    # Dark control strip at the bottom
                    ft.Container(
                        bgcolor=ft.Colors.GREY_900,
                        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                        expand=False,
                        content=ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            spacing=10,
                            controls=[
                                camera_selector,
                                camera_status,
                                take_photo_btn,
                            ],
                        ),
                    ),
                ],
            )
        ],
    )
