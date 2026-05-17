"""
Page 4 — Photo Preview
-----------------------
Shows the selected photo (from camera or gallery) with the Analyze button.
No camera widget here — analysis is triggered from this page.

AppBar and NavigationBar (index=1) are set at page level in main.py.
"""

import flet as ft


def build_preview_view(
    *,
    preview_image: ft.Image,      # The selected photo thumbnail
    source_text: ft.Text,         # e.g. "camera_photo.jpg  (Camera)"
    status: ft.Text,              # General status / error messages
    analyze_btn: ft.FilledButton, # Sends image to OpenRouter; disabled until image ready
) -> ft.View:
    """Build and return the photo preview view."""
    return ft.View(
        route="/preview",
        scroll=ft.ScrollMode.AUTO,
        controls=[
            ft.SafeArea(
                content=ft.Container(
                    padding=16,
                    content=ft.Column(
                        spacing=16,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            source_text,
                            ft.Container(
                                bgcolor=ft.Colors.GREY_100,
                                border_radius=12,
                                padding=8,
                                content=preview_image,
                            ),
                            analyze_btn,
                            status,
                        ],
                    ),
                )
            )
        ],
    )
