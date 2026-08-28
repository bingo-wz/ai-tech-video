"""Optional Manim clip for deterministic JVM map construction.

Render with:
    manim -qh --format=mp4 animations/runtime_map.py JvmRuntimeMap

Copy the resulting MP4 under assets/video/ before referencing it from a scene.
"""

from manim import (
    BLUE_B,
    DOWN,
    FadeIn,
    LaggedStart,
    RoundedRectangle,
    Scene,
    Text,
    UP,
    VGroup,
    WHITE,
    Write,
)


BACKGROUND = "#0B1020"
SURFACE = "#141B31"
ACCENT = "#73D2FF"
MUTED = "#A8B0C8"


class JvmRuntimeMap(Scene):
    def construct(self) -> None:
        self.camera.background_color = BACKGROUND
        title = Text("JVM Runtime Data Areas", color=WHITE, font_size=48).to_edge(UP)
        shell = RoundedRectangle(
            width=12.5,
            height=5.8,
            corner_radius=0.25,
            stroke_color=MUTED,
            stroke_opacity=0.65,
            fill_color=SURFACE,
            fill_opacity=0.8,
        ).shift(DOWN * 0.35)

        def area(label: str, width: float, height: float) -> VGroup:
            box = RoundedRectangle(
                width=width,
                height=height,
                corner_radius=0.18,
                stroke_color=ACCENT,
                fill_color=BLUE_B,
                fill_opacity=0.12,
            )
            text = Text(label, color=WHITE, font_size=28)
            return VGroup(box, text)

        private = VGroup(
            area("PC Register", 3.2, 1.35),
            area("Java Stack", 3.2, 1.35),
            area("Native Stack", 3.2, 1.35),
        ).arrange(buff=0.45).shift(DOWN * -0.45)
        shared = VGroup(
            area("Heap", 5.0, 1.7),
            area("Method Area", 5.0, 1.7),
        ).arrange(buff=0.55).shift(DOWN * 1.45)

        self.play(Write(title), FadeIn(shell), run_time=0.7)
        self.play(
            LaggedStart(*[FadeIn(item, shift=DOWN * 0.15) for item in private], lag_ratio=0.18),
            run_time=1.0,
        )
        self.play(
            LaggedStart(*[FadeIn(item, shift=DOWN * 0.15) for item in shared], lag_ratio=0.25),
            run_time=0.9,
        )
        self.wait(0.5)
