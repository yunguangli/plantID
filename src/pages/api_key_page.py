"""
Page 1 — API Key Setup
-----------------------
This is the first screen the user sees. They enter their OpenRouter API key
and choose a vision model. Pressing "Connect" sends a test request to the
OpenRouter /auth/key endpoint to confirm the key is valid before proceeding.

Why pass controls from main.py instead of creating them here?
  - Controls like api_key_field and submit_btn are created ONCE in main.py
    and shared across multiple pages / rebuilds. This lets main.py read
    their values and update them (e.g. disable the button while loading)
    without having to reconstruct the entire view.
"""

import flet as ft


def build_api_key_view(
    *,
    api_key_field: ft.TextField,   # Password-style input for the API key
    model_field: ft.TextField,     # Model id, e.g. "openrouter/auto:free"
    submit_btn: ft.FilledButton,   # Disabled while the auth request is in-flight
    error_text: ft.Text,           # Inline error — hidden when there is no error
) -> ft.View:
    """Build and return the API key entry view."""
    return ft.View(
        route="/login",
        scroll=ft.ScrollMode.AUTO,
        controls=[
            ft.SafeArea(
                # SafeArea keeps content away from notches and status bars on mobile
                content=ft.Container(
                    padding=16,
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            ft.Text("Plant ID", size=30, weight=ft.FontWeight.BOLD),
                            ft.Text("Enter your OpenRouter API key to get started."),
                            api_key_field,
                            model_field,
                            submit_btn,
                            error_text,  # Shown in red when auth fails
                        ],
                    ),
                )
            )
        ],
    )