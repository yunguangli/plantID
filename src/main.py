"""
main.py â€” Plant ID App entry point (v2)
---------------------------------------
App flow:
  /login   â†’  Enter OpenRouter API key (validated against /auth/key)
               No AppBar, no NavigationBar. Cannot return here after auth.
  /home    â†’  Two buttons: Gallery and Camera. No camera widget.
  /camera  â†’  Full-screen camera viewfinder; back button returns to /home.
  /preview â†’  Shows selected photo + "Analyze Plant" button.
  /result  â†’  English + Chinese identification report.

Architecture:
  - AppState dataclass holds api_key, model, image_bytes, analysis_result.
    Accessed by all closures via the enclosing main() scope (no session needed).
  - page.appbar and page.navigation_bar are set per-route in route_change().
    NavBar has 3 destinations (Identify / Preview / Results); guarded so
    Preview requires an image and Results requires a completed analysis.
  - Auth guard in route_change(): /login redirects to /home when authenticated;
    any other route redirects to /login when unauthenticated.
  - view_pop() prevents back-navigating into /login after authentication.
  - Camera initializes only when /camera is first entered (not on app start).
  - Analysis prompt requests JSON with English + Chinese keys in one call.
"""

import base64
import json
from dataclasses import dataclass, field

import flet as ft
import flet_camera as fc
import httpx

from pages.api_key_page import build_api_key_view
from pages.home_page import build_home_view
from pages.camera_page import build_camera_view
from pages.preview_page import build_preview_view
from pages.result_page import build_result_view


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "openrouter/free"
EMPTY_IMAGE_SRC = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwC"
    "AAAAC0lEQVR42mP8/wIAAgMBAp0YVwAAAABJRU5ErkJggg=="
)

# Routes that show the NavigationBar (post-login main flow)
NAV_ROUTES = ["/home", "/preview", "/result"]


# â”€â”€ Data models â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

@dataclass
class AnalysisResult:
    plant_name: str
    plant_name_zh: str
    confidence: float | None
    care_tips: list[str]
    care_tips_zh: list[str]
    summary: str
    summary_zh: str
    raw_message: str


@dataclass
class AppState:
    """Shared application state; accessible from all closures in main()."""
    api_key: str = ""
    model: str = DEFAULT_MODEL
    image_bytes: bytes | None = None
    image_name: str = ""
    analysis_result: AnalysisResult | None = None


def parse_analysis_text(message: str) -> AnalysisResult:
    """Extract structured data from the OpenRouter JSON response."""
    default = AnalysisResult(
        plant_name="Unknown",
        plant_name_zh="æœªçŸ¥",
        confidence=None,
        care_tips=[],
        care_tips_zh=[],
        summary=message.strip() if message else "No response returned.",
        summary_zh="",
        raw_message=message,
    )
    if not message:
        return default

    trimmed = message.strip()
    json_start = trimmed.find("{")
    json_end = trimmed.rfind("}")
    if json_start == -1 or json_end == -1 or json_end <= json_start:
        return default

    try:
        parsed = json.loads(trimmed[json_start: json_end + 1])
    except json.JSONDecodeError:
        return default

    def _str_list(key: str) -> list[str]:
        raw = parsed.get(key)
        if isinstance(raw, list):
            return [str(t).strip() for t in raw if str(t).strip()]
        return []

    name = str(parsed.get("plant_name") or "Unknown").strip()
    name_zh = str(parsed.get("plant_name_zh") or "æœªçŸ¥").strip()

    raw_conf = parsed.get("confidence")
    confidence: float | None = None
    if isinstance(raw_conf, (int, float)):
        confidence = max(0.0, min(1.0, float(raw_conf)))

    summary = str(parsed.get("summary") or default.summary).strip()
    summary_zh = str(parsed.get("summary_zh") or "").strip()

    return AnalysisResult(
        plant_name=name,
        plant_name_zh=name_zh,
        confidence=confidence,
        care_tips=_str_list("care_tips"),
        care_tips_zh=_str_list("care_tips_zh"),
        summary=summary,
        summary_zh=summary_zh,
        raw_message=message,
    )




# â”€â”€ Main â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

async def main(page: ft.Page):
    # â”€â”€ Page-level settings â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    page.title = "Plant ID"
    page.padding = 0
    page.scroll = None

    # â”€â”€ Shared application state â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    state = AppState()

    # â”€â”€ Login controls (created once) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    api_key_field = ft.TextField(
        label="OpenRouter API Key",
        password=True,
        can_reveal_password=True,
        hint_text="sk-or-v1-...",
    )
    model_field = ft.TextField(label="Model", value=DEFAULT_MODEL)
    api_key_error = ft.Text("", color=ft.Colors.ERROR, size=13, visible=False)
    submit_btn = ft.FilledButton(
        content="Connect to OpenRouter",
        icon=ft.Icons.LINK,
    )

    # â”€â”€ Camera controls (created once; reused across /camera visits) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    camera = fc.Camera(preview_enabled=True, expand=True)
    camera_status = ft.Text(
        "Initializing camera...", size=12, italic=True,
        color=ft.Colors.WHITE_70,
    )
    camera_selector = ft.Dropdown(label="Camera", options=[])
    take_photo_btn = ft.FilledButton(
        content="Capture",
        icon=ft.Icons.CAMERA,
        disabled=True,
    )
    camera_initialized = False
    available_cameras: list[fc.CameraDescription] = []

    # â”€â”€ Preview controls (created once) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    preview_image = ft.Image(
        src=EMPTY_IMAGE_SRC, height=300, fit=ft.BoxFit.CONTAIN, visible=False,
    )
    source_text = ft.Text(
        "No image selected.", color=ft.Colors.ON_SURFACE_VARIANT,
    )
    status = ft.Text("")
    is_analyzing = False
    analyze_btn = ft.FilledButton(
        content="Analyze Plant",
        icon=ft.Icons.SPA,
        disabled=True,
    )

    # â”€â”€ Result controls (created once) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    result_image = ft.Image(
        src=EMPTY_IMAGE_SRC, height=260, fit=ft.BoxFit.CONTAIN,
    )
    result_name = ft.Text(size=28, weight=ft.FontWeight.W_600)
    result_name_zh = ft.Text(size=20, color=ft.Colors.ON_SURFACE_VARIANT)
    result_confidence = ft.Container(
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        bgcolor=ft.Colors.LIGHT_GREEN_200,
        border_radius=999,
        content=ft.Text("", size=12, weight=ft.FontWeight.BOLD),
    )
    result_summary = ft.Text(size=14)
    result_summary_zh = ft.Text(size=14)
    result_tips = ft.Column(spacing=4)
    result_tips_zh = ft.Column(spacing=4)

    # â”€â”€ SnackBar for navigation guard messages â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    nav_snack = ft.SnackBar(content=ft.Text(""))
    page.overlay.append(nav_snack)

    # â”€â”€ File picker (registered once as a service control) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    gallery_picker = ft.FilePicker()
    page.services.append(gallery_picker)

    # â”€â”€ Shared helpers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def sync_analyze_btn():
        """Enable the Analyze button only when an image is ready and idle."""
        analyze_btn.disabled = is_analyzing or state.image_bytes is None

    def show_snack(message: str):
        nav_snack.content = ft.Text(message)
        nav_snack.open = True
        page.update()

    async def show_alert(title: str, message: str):
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(title),
            content=ft.Text(message),
            actions_alignment=ft.MainAxisAlignment.END,
        )
        dlg.actions = [ft.TextButton("OK", on_click=lambda _: page.pop_dialog())]
        page.show_dialog(dlg)

    def _set_selected_image(image_bytes: bytes, name: str, source: str):
        """Store the selected image and update the preview controls."""
        state.image_bytes = image_bytes
        state.image_name = name
        # Convert bytes to base64 data URI for ft.Image display
        b64 = base64.b64encode(image_bytes).decode("ascii")
        preview_image.src = f"data:image/jpeg;base64,{b64}"
        preview_image.visible = True
        source_text.value = f"{name}  ({source})"
        status.value = "Image ready. Tap 'Analyze Plant' to identify."
        sync_analyze_btn()

    # â”€â”€ NavigationBar factory â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    async def on_nav_change(e: ft.ControlEvent):
        """
        Handle NavigationBar taps. Guards:
          - 'Preview' (idx=1): requires an image to be selected.
          - 'Results' (idx=2): requires a completed analysis.
        """
        idx = e.control.selected_index
        if idx == 1 and state.image_bytes is None:
            show_snack("Take a photo or pick from gallery first.")
            current_idx = NAV_ROUTES.index(page.route) if page.route in NAV_ROUTES else 0
            page.navigation_bar.selected_index = current_idx
            page.update()
            return
        if idx == 2 and state.analysis_result is None:
            show_snack("Analyze a photo first to see results.")
            current_idx = NAV_ROUTES.index(page.route) if page.route in NAV_ROUTES else 0
            page.navigation_bar.selected_index = current_idx
            page.update()
            return
        await page.push_route(NAV_ROUTES[idx])

    def _make_nav_bar(selected_index: int) -> ft.NavigationBar:
        return ft.NavigationBar(
            selected_index=selected_index,
            on_change=on_nav_change,
            destinations=[
                ft.NavigationBarDestination(
                    icon=ft.Icons.CAMERA_ALT_OUTLINED,
                    selected_icon=ft.Icons.CAMERA_ALT,
                    label="Identify",
                ),
                ft.NavigationBarDestination(
                    icon=ft.Icons.IMAGE_OUTLINED,
                    selected_icon=ft.Icons.IMAGE,
                    label="Preview",
                ),
                ft.NavigationBarDestination(
                    icon=ft.Icons.SPA_OUTLINED,
                    selected_icon=ft.Icons.SPA,
                    label="Results",
                ),
            ],
        )

    # â”€â”€ AppBar factory â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def _make_app_bar(title: str, *, back_to_home: bool = False) -> ft.AppBar:
        async def go_home(_: ft.ControlEvent):
            await page.push_route("/home")

        return ft.AppBar(
            title=ft.Text(title),
            center_title=True,
            bgcolor=ft.Colors.GREEN_700,
            color=ft.Colors.WHITE,
            automatically_imply_leading=False,
            leading=(
                ft.IconButton(
                    icon=ft.Icons.ARROW_BACK,
                    on_click=go_home,
                )
                if back_to_home
                else None
            ),
        )

    # â”€â”€ Gallery picker â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    async def pick_gallery_image(_: ft.ControlEvent):
        """Open the file picker, store the selected image, navigate to /preview."""
        files = await gallery_picker.pick_files(
            allow_multiple=False,
            allowed_extensions=["jpg", "jpeg", "png", "webp"],
        )
        if not files:
            return

        sel = files[0]
        image_bytes: bytes | None = None
        name = sel.name or "uploaded_image"

        if path := getattr(sel, "path", None):
            try:
                with open(path, "rb") as f:
                    image_bytes = f.read()
            except OSError as ex:
                await show_alert("Upload failed", str(ex))
                return

        if image_bytes is None:
            raw = getattr(sel, "bytes", None)
            if isinstance(raw, (bytes, bytearray)):
                image_bytes = bytes(raw)

        if not image_bytes:
            await show_alert(
                "Upload failed",
                "File data unavailable. Try another image.",
            )
            return

        _set_selected_image(image_bytes, name, "Gallery")
        await page.push_route("/preview")

    # â”€â”€ Camera helpers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def _camera_label(cam: fc.CameraDescription) -> str:
        return f"{cam.lens_direction.value.capitalize()} camera"

    async def get_cameras():
        """Query available cameras and auto-initialize the back camera."""
        nonlocal available_cameras
        cameras = await camera.get_available_cameras()
        available_cameras = cameras

        if not cameras:
            camera_status.value = "No cameras found on this device."
            page.update()
            return

        camera_selector.options = [
            ft.DropdownOption(key=c.name, text=_camera_label(c))
            for c in cameras
        ]
        back = next(
            (c for c in cameras if c.lens_direction == fc.CameraLensDirection.BACK),
            cameras[0],
        )
        camera_selector.value = back.name
        page.update()
        await init_camera()

    async def init_camera(e: ft.ControlEvent | None = None):
        """Initialize (or reinitialize) the currently selected camera."""
        nonlocal camera_initialized
        if not available_cameras:
            return
        selected = next(
            (c for c in available_cameras if c.name == camera_selector.value),
            available_cameras[0],
        )
        camera_status.value = f"Initializing {_camera_label(selected)}..."
        take_photo_btn.disabled = True
        camera_initialized = False
        page.update()

        await camera.initialize(
            description=selected,
            resolution_preset=fc.ResolutionPreset.MEDIUM,
            enable_audio=False,
        )
        camera_initialized = True
        take_photo_btn.disabled = False
        camera_status.value = "Camera ready."
        page.update()

    async def take_camera_photo(_: ft.ControlEvent):
        """Capture a still image from the camera, then navigate to /preview."""
        if not camera_initialized:
            await show_alert("Camera not ready", "Wait for camera to initialize.")
            return
        camera_status.value = "Capturing..."
        page.update()
        data = await camera.take_picture()
        if data:
            camera_status.value = "Camera ready."
            _set_selected_image(data, "camera_photo.jpg", "Camera")
            await page.push_route("/preview")
        else:
            camera_status.value = "Capture failed — no image data returned."
        page.update()

    async def on_camera_state_change(e: fc.CameraStateEvent):
        nonlocal camera_initialized
        if e.has_error:
            camera_initialized = False
            take_photo_btn.disabled = True
            camera_status.value = f"Camera error: {e.error_description}"
            page.update()

    camera.on_state_change = on_camera_state_change
    camera_selector.on_change = init_camera
    take_photo_btn.on_click = take_camera_photo

    # â”€â”€ OpenRouter analysis â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def _extract_content(content: str | list | None) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "\n".join(
                str(item.get("text", ""))
                for item in content
                if isinstance(item, dict) and item.get("type") == "text"
            )
        return ""

    async def analyze(_: ft.ControlEvent):
        nonlocal is_analyzing
        if state.image_bytes is None:
            await show_alert("No image", "Select or capture an image first.")
            return

        is_analyzing = True
        status.value = "Sending to OpenRouter..."
        sync_analyze_btn()
        page.update()

        image_b64 = base64.b64encode(state.image_bytes).decode("ascii")
        payload = {
            "model": state.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a plant identification assistant. "
                        "Always respond with valid JSON only, no markdown fences."
                    ),
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Identify the plant in this image. Return ONLY valid JSON "
                                "with exactly these keys: "
                                "plant_name (English common name, string), "
                                "plant_name_zh (Chinese name, e.g. å‘æ—¥è‘µ, string), "
                                "confidence (number 0..1 or null), "
                                "summary (2-3 sentence English description, string), "
                                "summary_zh (same description in Chinese, 2-3 sentences, string), "
                                "care_tips (array of 2-3 short English care tips), "
                                "care_tips_zh (same care tips in Chinese, array)."
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            },
                        },
                    ],
                },
            ],
            "temperature": 0.2,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    OPENROUTER_URL,
                    headers={
                        "Authorization": f"Bearer {state.api_key}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://plantid.local",
                        "X-Title": "PlantID Flet App",
                    },
                    json=payload,
                )
        except httpx.TimeoutException:
            is_analyzing = False
            status.value = "Request timed out."
            sync_analyze_btn()
            page.update()
            await show_alert("Timeout", "OpenRouter request timed out. Try again.")
            return
        except httpx.HTTPError as ex:
            is_analyzing = False
            status.value = "Network error."
            sync_analyze_btn()
            page.update()
            await show_alert("Network error", str(ex))
            return

        is_analyzing = False
        sync_analyze_btn()

        if resp.status_code != 200:
            details = resp.text
            try:
                err = resp.json().get("error") or {}
                details = str(err.get("message") or details)
            except ValueError:
                pass
            status.value = f"Error {resp.status_code}."
            page.update()
            await show_alert("OpenRouter error", details)
            return

        try:
            body = resp.json()
        except ValueError:
            status.value = "Invalid JSON response."
            page.update()
            await show_alert("Invalid response", "OpenRouter returned invalid JSON.")
            return

        choices = body.get("choices") or []
        if not choices:
            status.value = "No result returned."
            page.update()
            await show_alert("No result", "OpenRouter returned no choices.")
            return

        msg = choices[0].get("message") if isinstance(choices[0], dict) else {}
        text = _extract_content(msg.get("content") if isinstance(msg, dict) else None)
        result = parse_analysis_text(text)
        state.analysis_result = result

        # Populate result controls
        conf_text = f"{result.confidence:.0%}" if result.confidence is not None else "N/A"
        b64 = base64.b64encode(state.image_bytes).decode("ascii")
        result_image.src = f"data:image/jpeg;base64,{b64}"
        result_name.value = result.plant_name
        result_name_zh.value = result.plant_name_zh
        result_confidence.content = ft.Text(
            conf_text, size=12, weight=ft.FontWeight.BOLD,
        )
        result_summary.value = result.summary
        result_summary_zh.value = result.summary_zh or "ï¼ˆæœªè¿”å›žä¸­æ–‡ç®€ä»‹ï¼‰"
        result_tips.controls = (
            [ft.Text(f"- {t}", size=14) for t in result.care_tips]
            or [ft.Text("• No care tips returned.", size=14)]
        )
        result_tips_zh.controls = (
            [ft.Text(f"- {t}", size=14) for t in result.care_tips_zh]
            or [ft.Text("• æœªè¿”å›žæŠ¤ç†å»ºè®®ã€‚", size=14)]
        )
        status.value = "Analysis complete."
        page.update()
        await page.push_route("/result")

    analyze_btn.on_click = analyze

    # â”€â”€ API key validation â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    async def handle_submit(_: ft.ControlEvent):
        """
        Validate the API key against OpenRouter /auth/key.
        On success, store in state and navigate to /home.
        On failure, show an inline error (no navigation).
        """
        key = (api_key_field.value or "").strip()
        model = (model_field.value or "").strip()

        api_key_error.visible = False
        page.update()

        if not key:
            api_key_error.value = "API key cannot be empty."
            api_key_error.visible = True
            page.update()
            return
        if not model:
            api_key_error.value = "Model cannot be empty."
            api_key_error.visible = True
            page.update()
            return

        submit_btn.disabled = True
        submit_btn.content = "Connecting..."
        page.update()

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    "https://openrouter.ai/api/v1/auth/key",
                    headers={"Authorization": f"Bearer {key}"},
                )
        except httpx.TimeoutException:
            submit_btn.disabled = False
            submit_btn.content = "Connect to OpenRouter"
            api_key_error.value = "Connection timed out. Check your network."
            api_key_error.visible = True
            page.update()
            return
        except httpx.HTTPError as ex:
            submit_btn.disabled = False
            submit_btn.content = "Connect to OpenRouter"
            api_key_error.value = f"Network error: {ex}"
            api_key_error.visible = True
            page.update()
            return

        submit_btn.disabled = False
        submit_btn.content = "Connect to OpenRouter"

        if resp.status_code != 200:
            try:
                msg = ((resp.json().get("error") or {}).get("message") or resp.text)
            except ValueError:
                msg = resp.text
            api_key_error.value = f"Invalid key ({resp.status_code}): {msg}"
            api_key_error.visible = True
            page.update()
            return

        # Auth success â€” store credentials and enter the main app
        state.api_key = key
        state.model = model
        page.update()
        await page.push_route("/home")

    submit_btn.on_click = handle_submit

    # â”€â”€ Routing â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    async def route_change(_: ft.RouteChangeEvent | None = None):
        """
        Rebuild the single-view stack and set page-level AppBar / NavigationBar
        for the current route.

        Auth guard:
          - Unauthenticated users (state.api_key is empty) always redirect to /login.
          - Authenticated users on /login redirect to /home.

        Flat navigation: page.views always has exactly one view. The native back
        button is handled by view_pop() which blocks returning to /login.
        """
        route = page.route
        page.views.clear()

        # â”€â”€ Auth guard â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
        if route != "/login" and not state.api_key:
            await page.push_route("/login")
            return
        if route == "/login" and state.api_key:
            await page.push_route("/home")
            return

        # â”€â”€ Build the appropriate view â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
        if route == "/login":
            page.views.append(
                build_api_key_view(
                    api_key_field=api_key_field,
                    model_field=model_field,
                    submit_btn=submit_btn,
                    error_text=api_key_error,
                )
            )
            page.appbar = None
            page.navigation_bar = None

        elif route == "/home":
            page.views.append(
                build_home_view(
                    on_gallery=pick_gallery_image,
                    on_camera=go_to_camera,
                )
            )
            page.appbar = _make_app_bar("Plant ID")
            page.navigation_bar = _make_nav_bar(0)

        elif route == "/camera":
            page.views.append(
                build_camera_view(
                    camera=camera,
                    camera_selector=camera_selector,
                    camera_status=camera_status,
                    take_photo_btn=take_photo_btn,
                )
            )
            page.appbar = _make_app_bar("Camera", back_to_home=True)
            page.navigation_bar = None
            page.update()
            if not available_cameras:
                # First visit: discover cameras and initialize.
                await get_cameras()
            else:
                # Subsequent visits: re-initialize the controller so the
                # camera is ready after a previous take_picture() call.
                await init_camera()
            return  # Already called page.update() above

        elif route == "/preview":
            page.views.append(
                build_preview_view(
                    preview_image=preview_image,
                    source_text=source_text,
                    status=status,
                    analyze_btn=analyze_btn,
                )
            )
            page.appbar = _make_app_bar("Preview")
            page.navigation_bar = _make_nav_bar(1)

        elif route == "/result":
            page.views.append(
                build_result_view(
                    result_image=result_image,
                    result_name=result_name,
                    result_name_zh=result_name_zh,
                    result_confidence=result_confidence,
                    result_summary=result_summary,
                    result_summary_zh=result_summary_zh,
                    result_tips=result_tips,
                    result_tips_zh=result_tips_zh,
                    on_new_photo=start_over,
                )
            )
            page.appbar = _make_app_bar("Results")
            page.navigation_bar = _make_nav_bar(2)

        else:
            await page.push_route("/home")
            return

        page.update()

    async def view_pop(e: ft.ViewPopEvent):
        """
        Prevent the native back button from exposing /login after authentication.
        With flat navigation there is normally only one view in the stack.
        This is a safety net for any edge case where multiple views exist.
        """
        if len(page.views) > 1:
            page.views.pop()
            top = page.views[-1]
            if top.route == "/login" and state.api_key:
                await page.push_route("/home")
                return
            await page.push_route(top.route)

    # â”€â”€ Additional navigation helpers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    async def go_to_camera(_: ft.ControlEvent):
        await page.push_route("/camera")

    async def start_over(_: ft.ControlEvent):
        """Reset image + analysis state and go back to /home."""
        state.image_bytes = None
        state.image_name = ""
        state.analysis_result = None
        preview_image.src = EMPTY_IMAGE_SRC
        preview_image.visible = False
        source_text.value = "No image selected."
        status.value = ""
        sync_analyze_btn()
        await page.push_route("/home")

    # â”€â”€ Wire up routing and start â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    page.on_route_change = route_change
    page.on_view_pop = view_pop

    await page.push_route("/login")


app = ft.run(main)
