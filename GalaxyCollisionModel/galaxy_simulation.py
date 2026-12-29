import math
import random

from galaxy_gas_cloud import GasCloud
from galaxy_star import Star


PALETTES = (
    ("#f8e6bd", "#f7c77f", "#f59e87", "#d9a6ff", "#91cfff"),
    ("#d5e8ff", "#9ecbff", "#81e0e8", "#b8a8ff", "#ffe4b2"),
)


class GalaxySimulation:
    STAR_COUNT = 14400
    BACKGROUND_STAR_COUNT = 420
    GAS_CLOUD_COUNT = 190
    DURATION = 56.0
    GRAVITATIONAL_STRENGTH = 54.0
    GRAVITY_SOFTENING = 0.52
    MAX_INTEGRATION_STEP = 1 / 480

    def __init__(self, seed: int = 23) -> None:
        self.rng = random.Random(seed)
        self.stars = self._make_stars()
        self.background_stars = self._make_background_stars()
        self.gas_clouds = self._make_gas_clouds()
        self.dynamics_progress: float | None = None

    def _make_stars(self) -> list[Star]:
        stars: list[Star] = []
        for galaxy in range(2):
            palette = PALETTES[galaxy]
            for _ in range(self.STAR_COUNT // 2):
                radius = self.rng.random() ** 0.72
                arm = self.rng.randrange(4)
                arm_offset = self.rng.gauss(0, 0.32)
                base_angle = arm * math.tau / 4
                angle = base_angle + 2.8 * math.log(radius + 0.08) + arm_offset
                if self.rng.random() < 0.24:
                    angle = self.rng.uniform(0, math.tau)
                if self.rng.random() < 0.2:
                    radius *= self.rng.uniform(0.02, 0.18)
                population = self.rng.choices(
                    ("young", "middle-aged", "old"), weights=(9, 24, 67), k=1
                )[0]
                if population == "young":
                    color = "#91eaff" if galaxy == 0 else "#a5d9ff"
                elif population == "middle-aged":
                    color = palette[3]
                else:
                    color = "#f8e6bd" if galaxy == 0 else "#ffe4b2"
                stars.append(
                    Star(
                        galaxy=galaxy,
                        radius=radius,
                        angle=angle,
                        arm_offset=arm_offset,
                        size=(
                            self.rng.choices((1.1, 1.7, 2.3), (35, 48, 17))[0]
                            if population == "young"
                            else self.rng.choices(
                                (0.65, 0.9, 1.2, 1.6), (24, 43, 27, 6)
                            )[0]
                        ),
                        color=color,
                        twinkle=self.rng.uniform(0, math.tau),
                        population=population,
                    )
                )
        return stars

    def _make_background_stars(self) -> list[tuple[float, float, float, str]]:
        colors = ("#52658d", "#7385ad", "#becff2", "#ffffff", "#6e91c6")
        return [
            (
                self.rng.random(),
                self.rng.random(),
                self.rng.choice((0.6, 0.8, 1.0, 1.4)),
                self.rng.choice(colors),
            )
            for _ in range(self.BACKGROUND_STAR_COUNT)
        ]

    def _make_gas_clouds(self) -> list[GasCloud]:
        clouds: list[GasCloud] = []
        colors = (("#70415e", "#8d5572", "#a46a83"), ("#344c78", "#416b91", "#597fa3"))
        for galaxy in range(2):
            for _ in range(self.GAS_CLOUD_COUNT // 2):
                clouds.append(
                    GasCloud(
                        galaxy=galaxy,
                        radius=self.rng.uniform(0.16, 0.96),
                        angle=self.rng.uniform(0, math.tau),
                        size=self.rng.uniform(2.0, 6.5),
                        color=self.rng.choice(colors[galaxy]),
                    )
                )
        return clouds

    def trajectory(self, progress: float, width: int) -> tuple[float, float, float]:
        encounter = 0.57
        if progress < encounter:
            u = progress / encounter
            separation = 0.31 * (1 - u) + 0.035
            angle = -0.35 + 0.85 * u
            interaction = max(0.0, (u - 0.38) / 0.62)
        else:
            u = (progress - encounter) / (1 - encounter)
            separation = 0.035 * (1 - u) + 0.155 * math.sin(math.pi * u) ** 1.15
            angle = 0.5 + math.tau * 0.82 * u
            interaction = 1.0
        return separation * width, angle, min(1.0, interaction)

    def world_centers(
        self, progress: float, width: int, height: int
    ) -> list[tuple[float, float]]:
        separation, orbit_angle, _ = self.trajectory(progress, width)
        scale = max(1.0, min(width * 0.23, height * 0.31))
        center_x, center_y = width * 0.5, height * 0.52
        center_y += math.sin(orbit_angle * 0.75) * height * 0.035
        axis_x, axis_y = math.cos(orbit_angle), math.sin(orbit_angle) * 0.42
        return [
            ((center_x - axis_x * separation) / scale,
             (center_y - axis_y * separation) / scale),
            ((center_x + axis_x * separation) / scale,
             (center_y + axis_y * separation) / scale),
        ]

    def _initialize_stars(self) -> None:
        disk_height = 0.58
        softening_squared = self.GRAVITY_SOFTENING**2
        for star in self.stars:
            direction = 1 if star.galaxy == 0 else -1
            radius = star.radius
            omega = math.sqrt(
                self.GRAVITATIONAL_STRENGTH
                / (radius * radius + softening_squared) ** 1.5
            )
            orbital_speed = omega * radius
            star.x = math.cos(star.angle) * radius
            star.y = math.sin(star.angle) * radius * disk_height
            star.vx = -math.sin(star.angle) * direction * orbital_speed
            star.vy = math.cos(star.angle) * direction * orbital_speed * disk_height
        self._recenter_stars()
        self.dynamics_progress = 0.0

    def _recenter_stars(self) -> None:
        counts = [0, 0]
        totals = [[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]]
        for star in self.stars:
            values = totals[star.galaxy]
            values[0] += star.x
            values[1] += star.y
            values[2] += star.vx
            values[3] += star.vy
            counts[star.galaxy] += 1
        centers = [
            tuple(value / count for value in values)
            for values, count in zip(totals, counts)
        ]
        for star in self.stars:
            center_x, center_y, center_vx, center_vy = centers[star.galaxy]
            star.x -= center_x
            star.y -= center_y
            star.vx -= center_vx
            star.vy -= center_vy

    def _acceleration(
        self, x: float, y: float, galaxy: int, centers: list[tuple[float, float]]
    ) -> tuple[float, float]:
        own_dx, own_dy = -x, -y
        galaxy_center = centers[galaxy]
        companion_center = centers[1 - galaxy]
        companion_core_dx = companion_center[0] - galaxy_center[0]
        companion_core_dy = companion_center[1] - galaxy_center[1]
        companion_star_dx = companion_core_dx - x
        companion_star_dy = companion_core_dy - y
        softening_squared = self.GRAVITY_SOFTENING**2

        def softened_gravity(dx: float, dy: float) -> tuple[float, float]:
            distance_squared = dx * dx + dy * dy + softening_squared
            inverse_distance_cubed = 1.0 / (distance_squared * math.sqrt(distance_squared))
            strength = self.GRAVITATIONAL_STRENGTH * inverse_distance_cubed
            return dx * strength, dy * strength

        own_ax, own_ay = softened_gravity(own_dx, own_dy)
        companion_ax, companion_ay = softened_gravity(companion_star_dx, companion_star_dy)
        core_ax, core_ay = softened_gravity(companion_core_dx, companion_core_dy)
        return own_ax + companion_ax - core_ax, own_ay + companion_ay - core_ay

    def advance(self, progress: float, width: int, height: int) -> None:
        if self.dynamics_progress is None or progress < self.dynamics_progress:
            self._initialize_stars()
        current = self.dynamics_progress
        assert current is not None
        while current < progress:
            step = min(self.MAX_INTEGRATION_STEP, progress - current)
            next_progress = current + step
            centers_now = self.world_centers(current, width, height)
            centers_next = self.world_centers(next_progress, width, height)
            half_velocities: list[tuple[float, float]] = []
            for star in self.stars:
                ax, ay = self._acceleration(star.x, star.y, star.galaxy, centers_now)
                half_vx = star.vx + ax * step * 0.5
                half_vy = star.vy + ay * step * 0.5
                star.x += half_vx * step
                star.y += half_vy * step
                half_velocities.append((half_vx, half_vy))
            for star, (half_vx, half_vy) in zip(self.stars, half_velocities):
                ax, ay = self._acceleration(star.x, star.y, star.galaxy, centers_next)
                star.vx = half_vx + ax * step * 0.5
                star.vy = half_vy + ay * step * 0.5
            self._recenter_stars()
            current = next_progress
        self.dynamics_progress = progress

    def reset(self) -> None:
        self.dynamics_progress = None

    @staticmethod
    def phase(progress: float) -> tuple[str, str]:
        if progress < 0.39:
            return "APPROACH", "#9ecbff"
        if progress < 0.58:
            return "FIRST PASSAGE · TIDAL BRIDGES", "#c6a9ff"
        if progress < 0.79:
            return "RETURNING · GAS AND DUST COLLIDE", "#ffba93"
        return "COALESCENCE · MERGING CORES", "#ffc985"
