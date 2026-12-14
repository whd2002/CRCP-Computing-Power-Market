from dataclasses import dataclass
import math


@dataclass
class LearningConfig:
    width: int = 128
    diffusion_steps: int = 8
    actor_learning_rate: float = 0.0003
    critic_learning_rate: float = 0.0003
    discriminator_learning_rate: float = 0.0003
    gamma: float = 0.99
    tau: float = 0.005
    gan_weight: float = 0.01
    policy_noise: float = 0.2
    noise_clip: float = 0.5
    policy_delay: int = 2
    gradient_clip: float = 10.0

    def __post_init__(self):
        if self.width < 1 or self.diffusion_steps < 2 or self.policy_delay < 1:
            raise ValueError('Invalid network width, diffusion depth, or policy delay')
        rates = [self.actor_learning_rate, self.critic_learning_rate, self.discriminator_learning_rate, self.gradient_clip]
        if any(not math.isfinite(value) or value <= 0 for value in rates):
            raise ValueError('Learning rates and gradient limit must be finite and positive')
        if not 0 <= self.gamma <= 1 or not 0 < self.tau <= 1:
            raise ValueError('Invalid discount or target-update factor')
        if any(not math.isfinite(value) or value < 0 for value in [self.gan_weight, self.policy_noise, self.noise_clip]):
            raise ValueError('Noise and adversarial weights must be finite and nonnegative')
