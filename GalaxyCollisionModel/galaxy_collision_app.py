import math
import tkinter as tk
from tkinter import ttk

from galaxy_simulation import GalaxySimulation


BACKGROUND = "#050713"
PALE_TEXT = "#dce8ff"
MUTED_TEXT = "#8190b3"


class GalaxyCollisionApp:
    WIDTH = 1200
    HEIGHT = 760
    FRAME_MS = 33

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Galaxy Collision — A Gravitational Dance")
        self.root.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.root.minsize(760, 540)
        self.root.configure(bg=BACKGROUND)

        self.canvas = tk.Canvas(
            root,
            bg=BACKGROUND,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.speed = tk.DoubleVar(value=1.0)
        self.show_trails = tk.BooleanVar(value=True)
        self.show_vectors = tk.BooleanVar(value=True)
        self.simulation = GalaxySimulation()
        self._make_controls()

        self.star_ids: list[int] = []
        self.background_ids: list[int] = []
        self.gas_ids: list[int] = []
        self.arm_ids: list[list[tuple[int, int]]] = [[], []]
        self.trail_star_indices: list[int] = []
        self.trail_ids: list[int] = []
        self.trail_points: dict[int, list[tuple[float, float]]] = {}
        self.vector_star_indices: list[int] = []
        self.vector_ids: list[int] = []
        self.glow_ids: list[list[int]] = [[], []]
        self.shockwave_ids: list[int] = []
        self.last_width = 0
        self.last_height = 0
        self.elapsed = 0.0
        self.cycle_index = 0
        self.playing = True
        self.last_tick = 0
        self._build_scene()
        self.root.bind("<space>", self._toggle_play)
        self.root.bind("<r>", self._restart)
        self.root.bind("<Configure>", self._on_resize)
        self._animate()

    def _make_controls(self) -> None:
        controls = tk.Frame(self.root, bg="#0b1021", padx=12, pady=8)
        controls.pack(fill="x", side="bottom")

        self.play_button = ttk.Button(controls, text="Pause", command=self._toggle_play)
        self.play_button.pack(side="left", padx=(0, 8))
        ttk.Button(controls, text="Restart", command=self._restart).pack(
            side="left", padx=(0, 14)
        )
        tk.Label(
            controls,
            text="SIMULATION SPEED",
            fg=MUTED_TEXT,
            bg="#0b1021",
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", padx=(0, 7))
        ttk.Scale(
            controls,
            from_=0.25,
            to=2.5,
            variable=self.speed,
            orient="horizontal",
            length=140,
        ).pack(side="left", padx=(0, 18))
        tk.Checkbutton(
            controls,
            text="Star trails",
            variable=self.show_trails,
            fg="#bad5fa",
            bg="#0b1021",
            activebackground="#0b1021",
            activeforeground=PALE_TEXT,
            selectcolor="#18233d",
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 8))
        tk.Checkbutton(
            controls,
            text="Velocity vectors",
            variable=self.show_vectors,
            fg="#bad5fa",
            bg="#0b1021",
            activebackground="#0b1021",
            activeforeground=PALE_TEXT,
            selectcolor="#18233d",
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 10))
        self.phase_label = tk.Label(
            controls,
            text="APPROACH",
            fg="#9ecbff",
            bg="#0b1021",
            font=("Segoe UI", 9, "bold"),
        )
        self.phase_label.pack(side="left")
        self.time_label = tk.Label(
            controls,
            text="0.0 Gyr",
            fg=MUTED_TEXT,
            bg="#0b1021",
            font=("Segoe UI", 9),
        )
        self.time_label.pack(side="right")

    def _build_scene(self) -> None:
        c = self.canvas
        for _ in self.simulation.background_stars:
            self.background_ids.append(
                c.create_oval(0, 0, 0, 0, fill="#ffffff", outline="")
            )

        for _cloud in self.simulation.gas_clouds:
            self.gas_ids.append(
                c.create_oval(0, 0, 0, 0, outline="", stipple="gray50")
            )

        arm_colors = (("#a77d83", "#42303e"), ("#7499b8", "#27384c"))
        for galaxy in range(2):
            for _ in range(4):
                glow = c.create_line(
                    0, 0, 0, 0, fill=arm_colors[galaxy][0], width=3,
                    smooth=True, splinesteps=12,
                )
                dust = c.create_line(
                    0, 0, 0, 0, fill=arm_colors[galaxy][1], width=2,
                    smooth=True, splinesteps=12,
                )
                self.arm_ids[galaxy].append((glow, dust))

        trail_stride = max(5, math.ceil(len(self.simulation.stars) / 360))
        self.trail_star_indices = [
            index for index, star in enumerate(self.simulation.stars)
            if index % trail_stride == 0 and star.size >= 0.9
        ]
        self.trail_points = {index: [] for index in self.trail_star_indices}
        self.trail_ids = [
            c.create_line(
                0, 0, 0, 0, fill="#6688bc", width=1.1,
                smooth=True, splinesteps=6, state="hidden",
            )
            for _ in self.trail_star_indices
        ]
        self.star_ids = [
            c.create_oval(0, 0, 0, 0, fill=star.color, outline="")
            for star in self.simulation.stars
        ]

        vector_stride = max(29, math.ceil(len(self.simulation.stars) / 180))
        self.vector_star_indices = list(
            range(9, len(self.simulation.stars), vector_stride)
        )
        self.vector_ids = [
            c.create_line(
                0, 0, 0, 0, fill="#b9f1ff", width=1.1,
                arrow=tk.LAST, arrowshape=(5, 6, 2), state="hidden",
            )
            for _ in self.vector_star_indices
        ]

        for galaxy in range(2):
            self.glow_ids[galaxy] = [
                c.create_oval(0, 0, 0, 0, fill=color, outline="", stipple=stipple)
                for color, stipple in (
                    (("#261d39", "gray25"), ("#47324a", "gray25"),
                     ("#8b6572", "gray50"), ("#f3d9aa", "gray75"))
                    if galaxy == 0 else
                    (("#18293f", "gray25"), ("#294b68", "gray25"),
                     ("#4b7c98", "gray50"), ("#c5e8ff", "gray75"))
                )
            ]
        self.shockwave_ids = [
            c.create_oval(0, 0, 0, 0, outline=color, width=2, state="hidden")
            for color in ("#a981d0", "#e397bb", "#ffba93", "#ffdbac")
        ]

        self.title_id = c.create_text(
            28, 24, anchor="nw", text="A GRAVITATIONAL DANCE",
            fill=PALE_TEXT, font=("Segoe UI", 12, "bold"),
        )
        self.subtitle_id = c.create_text(
            29, 47, anchor="nw",
            text="Softened-gravity stellar tracers · galaxy centers follow a prescribed encounter",
            fill=MUTED_TEXT, font=("Segoe UI", 9),
        )
        self.detail_panel = c.create_rectangle(
            23, 72, 383, 190, fill="#0b1021", outline="#26324c", stipple="gray50"
        )
        self.detail_id = c.create_text(
            36, 82, anchor="nw", width=335, justify="left",
            text=(
                "STELLAR MOTION\n"
                "Stars orbit both softened galaxy potentials\n"
                "Differential rotation: inner stars orbit faster\n"
                "Blue-white = young stars   ·   gold = older stars\n"
                "Lines = recent paths   ·   arrows = orbital velocity\n"
                "Stars mostly pass through; gas clouds interact."
            ),
            fill="#bfcee8", font=("Consolas", 8),
        )
        self.motion_readout = c.create_text(
            36, 169, anchor="nw", text="TIDAL DISTORTION  ·  LOW",
            fill="#9ecbff", font=("Segoe UI", 8, "bold"),
        )
        self.legend_ids = [
            c.create_oval(0, 0, 0, 0, fill="#f3c987", outline=""),
            c.create_text(0, 0, text="GALAXY A", fill="#f3c987", anchor="w",
                          font=("Segoe UI", 8, "bold")),
            c.create_oval(0, 0, 0, 0, fill="#9ecbff", outline=""),
            c.create_text(0, 0, text="GALAXY B", fill="#9ecbff", anchor="w",
                          font=("Segoe UI", 8, "bold")),
        ]
        self.progress_bg = c.create_rectangle(0, 0, 0, 0, fill="#202945", outline="")
        self.progress_fg = c.create_rectangle(0, 0, 0, 0, fill="#9ecbff", outline="")
        self.time_marks = [
            c.create_text(0, 0, text="FIRST PASSAGE", fill="#c6a9ff",
                          font=("Segoe UI", 8, "bold")),
            c.create_text(0, 0, text="COALESCENCE", fill="#ffc985",
                          font=("Segoe UI", 8, "bold")),
        ]
        self._layout_hud(self.WIDTH, self.HEIGHT)

    def _layout_hud(self, width: int, height: int) -> None:
        self.canvas.coords(self.legend_ids[0], width - 184, 26, width - 176, 34)
        self.canvas.coords(self.legend_ids[1], width - 170, 30)
        self.canvas.coords(self.legend_ids[2], width - 91, 26, width - 83, 34)
        self.canvas.coords(self.legend_ids[3], width - 77, 30)
        left, right, y = 30, width - 30, height - 23
        self.canvas.coords(self.progress_bg, left, y, right, y + 3)
        self.canvas.coords(self.progress_fg, left, y, left, y + 3)
        self.canvas.coords(self.time_marks[0], left + (right-left) * 0.48, y - 10)
        self.canvas.coords(self.time_marks[1], left + (right-left) * 0.78, y - 10)

    def _animate(self) -> None:
        now = self.root.tk.call("clock", "milliseconds")
        if self.last_tick:
            delta = min(0.08, max(0, (int(now) - self.last_tick) / 1000))
            if self.playing:
                self.elapsed += delta * self.speed.get()
        self.last_tick = int(now)
        cycle_index = int(self.elapsed / self.simulation.DURATION)
        if cycle_index != self.cycle_index:
            self.cycle_index = cycle_index
            for points in self.trail_points.values():
                points.clear()
        progress = (self.elapsed % self.simulation.DURATION) / self.simulation.DURATION
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        if width != self.last_width or height != self.last_height:
            self.last_width, self.last_height = width, height
            self._layout_hud(width, height)
        self._draw_frame(progress, width, height, int(now) / 1000)
        self.root.after(self.FRAME_MS, self._animate)

    def _draw_spiral_arms(
        self,
        progress: float,
        centers: list[tuple[float, float]],
        scale: float,
        disk_height: float,
        interaction: float,
        orbit_angle: float,
    ) -> None:
        c = self.canvas
        for galaxy, center in enumerate(centers):
            direction = 1 if galaxy == 0 else -1
            disk_rotation = 0.16 * math.sin(orbit_angle + galaxy * math.pi)
            for arm, (glow_id, dust_id) in enumerate(self.arm_ids[galaxy]):
                points: list[float] = []
                dust_points: list[float] = []
                for step in range(38):
                    radius = 0.12 + 0.88 * step / 37
                    theta = (
                        arm * math.tau / 4
                        + 2.8 * math.log(radius + 0.08)
                        + direction * progress * math.tau * 0.78
                        + disk_rotation
                    )
                    stretch = 0.38 * interaction * radius**2 * math.cos(
                        theta - orbit_angle
                    ) ** 2
                    for target, offset, factor in (
                        (points, 0.0, 1.0), (dust_points, -0.18, 0.93)
                    ):
                        angle = theta + offset
                        arm_radius = (radius + stretch) * factor
                        target.extend((
                            center[0] + math.cos(angle) * arm_radius * scale,
                            center[1] + math.sin(angle) * arm_radius * scale * disk_height,
                        ))
                c.coords(glow_id, *points)
                c.coords(dust_id, *dust_points)

    def _draw_frame(self, progress: float, width: int, height: int, clock: float) -> None:
        c = self.canvas
        center_x, center_y = width * 0.5, height * 0.52
        separation, orbit_angle, interaction = self.simulation.trajectory(progress, width)
        center_y += math.sin(orbit_angle * 0.75) * height * 0.035
        axis_x, axis_y = math.cos(orbit_angle), math.sin(orbit_angle) * 0.42
        centers = [
            (center_x - axis_x * separation, center_y - axis_y * separation),
            (center_x + axis_x * separation, center_y + axis_y * separation),
        ]
        scale = min(width * 0.23, height * 0.31)
        disk_height = 0.58
        self.simulation.advance(progress, width, height)

        for item, (nx, ny, size, color) in zip(
            self.background_ids, self.simulation.background_stars
        ):
            x, y = nx * width, ny * height
            flicker = 0.76 + 0.24 * math.sin(clock * 1.7 + nx * 37 + ny * 91)
            r = size * flicker
            c.coords(item, x-r, y-r, x+r, y+r)
            c.itemconfigure(item, fill=color)

        self._draw_spiral_arms(
            progress, centers, scale, disk_height, interaction, orbit_angle
        )
        positions: list[tuple[float, float, float, float]] = []
        for star, item in zip(self.simulation.stars, self.star_ids):
            x = centers[star.galaxy][0] + star.x * scale
            y = centers[star.galaxy][1] + star.y * scale
            positions.append((x, y, star.vx, star.vy))
            flicker = 0.82 + 0.18 * math.sin(clock * 2.2 + star.twinkle)
            radius = star.size * flicker
            c.coords(item, x-radius, y-radius, x+radius, y+radius)

        for cloud, item in zip(self.simulation.gas_clouds, self.gas_ids):
            direction = 1 if cloud.galaxy == 0 else -1
            theta = cloud.angle + direction * progress * math.tau * 0.48
            center = centers[cloud.galaxy]
            x = center[0] + math.cos(theta) * cloud.radius * scale
            y = center[1] + math.sin(theta) * cloud.radius * scale * disk_height
            toward_x = math.cos(orbit_angle) * (1 if cloud.galaxy == 0 else -1)
            toward_y = math.sin(orbit_angle) * (1 if cloud.galaxy == 0 else -1)
            x += toward_x * scale * interaction * cloud.radius**2 * 0.2
            y += toward_y * scale * interaction * cloud.radius**2 * 0.2
            radius = cloud.size * (1 + interaction * 0.65)
            c.coords(item, x-radius, y-radius*0.65, x+radius, y+radius*0.65)
            c.itemconfigure(item, fill=cloud.color)

        for star_index, item in zip(self.trail_star_indices, self.trail_ids):
            x, y = positions[star_index][:2]
            points = self.trail_points[star_index]
            if not points or math.hypot(x-points[-1][0], y-points[-1][1]) > 1.0:
                points.append((x, y))
                del points[:-20]
            if self.show_trails.get() and len(points) > 1:
                c.coords(item, *(coordinate for point in points for coordinate in point))
                c.itemconfigure(item, state="normal")
            else:
                c.itemconfigure(item, state="hidden")

        for star_index, item in zip(self.vector_star_indices, self.vector_ids):
            x, y, velocity_x, velocity_y = positions[star_index]
            magnitude = math.hypot(velocity_x, velocity_y) or 1.0
            vector_x = velocity_x / magnitude
            vector_y = velocity_y / magnitude
            length = min(18, 5 + math.log1p(magnitude) * 3)
            c.coords(item, x, y, x + vector_x*length, y + vector_y*length)
            c.itemconfigure(item, state="normal" if self.show_vectors.get() else "hidden")

        for galaxy, (gx, gy) in enumerate(centers):
            core_radius = scale * (0.018 + interaction * 0.012)
            for ring, item in enumerate(self.glow_ids[galaxy]):
                radius = core_radius * (5.0 - ring * 1.05)
                c.coords(item, gx-radius, gy-radius, gx+radius, gy+radius)

        encounter_pulse = math.exp(-((progress - 0.57) / 0.055) ** 2)
        for ring, item in enumerate(self.shockwave_ids):
            radius = scale * (0.025 + ring * 0.024 + encounter_pulse * 0.1)
            if encounter_pulse > 0.08:
                c.coords(
                    item, center_x-radius, center_y-radius*disk_height,
                    center_x+radius, center_y+radius*disk_height,
                )
                c.itemconfigure(item, state="normal")
            else:
                c.itemconfigure(item, state="hidden")

        hud_ids = (
            [self.title_id, self.subtitle_id, self.detail_panel, self.detail_id,
             self.motion_readout]
            + self.legend_ids + [self.progress_bg, self.progress_fg] + self.time_marks
        )
        for item in hud_ids:
            c.tag_raise(item)

        left, right = 30, width - 30
        c.coords(self.progress_fg, left, height-23, left + (right-left)*progress, height-20)
        stage, color = self.simulation.phase(progress)
        self.phase_label.configure(text=stage, fg=color)
        self.time_label.configure(text=f"{progress * 8.4:0.1f} Gyr")
        if interaction < 0.25:
            tidal_state = "LOW"
        elif interaction < 0.72:
            tidal_state = "RISING"
        else:
            tidal_state = "STRONG"
        self.canvas.itemconfigure(
            self.motion_readout, text=f"TIDAL DISTORTION  ·  {tidal_state}"
        )

    def _toggle_play(self, _event: tk.Event | None = None) -> None:
        self.playing = not self.playing
        self.play_button.configure(text="Pause" if self.playing else "Resume")

    def _restart(self, _event: tk.Event | None = None) -> None:
        self.elapsed = 0
        self.cycle_index = 0
        self.simulation.reset()
        for points in self.trail_points.values():
            points.clear()
        self.last_tick = 0
        self.playing = True
        self.play_button.configure(text="Pause")

    def _on_resize(self, event: tk.Event) -> None:
        if event.widget is self.root:
            self.last_width = 0


def main() -> None:
    root = tk.Tk()
    GalaxyCollisionApp(root)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        root.destroy()
