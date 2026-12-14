from pathlib import Path
import numpy as np
import torch


class ReplayBuffer:
    def __init__(self, capacity, state_dim, action_dim, seed=2026):
        if capacity < 1:
            raise ValueError('Replay capacity must be positive')
        self.capacity, self.size, self.cursor = capacity, 0, 0
        self.random = np.random.default_rng(seed)
        self.arrays = {'state': np.empty((capacity, state_dim), dtype=np.float32),
                       'action': np.empty((capacity, action_dim), dtype=np.float32),
                       'reward': np.empty((capacity, 1), dtype=np.float32),
                       'next_state': np.empty((capacity, state_dim), dtype=np.float32),
                       'done': np.empty((capacity, 1), dtype=np.float32)}

    def append(self, state, action, reward, next_state, done):
        for key, value in zip(self.arrays, [state, action, reward, next_state, done]):
            converted = np.asarray(value, dtype=np.float32)
            if not np.all(np.isfinite(converted)):
                raise ValueError(f'Nonfinite replay field: {key}')
            self.arrays[key][self.cursor] = converted
        self.cursor = (self.cursor + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, count, device='cpu'):
        if not self.size:
            raise ValueError('Cannot sample an empty replay buffer')
        indices = self.random.integers(self.size, size=count)
        return [torch.as_tensor(array[indices], device=device) for array in self.arrays.values()]

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, **{key: value[:self.size] for key, value in self.arrays.items()})

    @classmethod
    def load(cls, path, seed=2026):
        with np.load(path, allow_pickle=False) as archive:
            size, state_dim = archive['state'].shape
            action_dim = archive['action'].shape[1]
            if size == 0:
                raise ValueError('Empty replay archive')
            buffer = cls(size, state_dim, action_dim, seed)
            for key, destination in buffer.arrays.items():
                source = archive[key]
                if source.shape != destination.shape or not np.all(np.isfinite(source)):
                    raise ValueError(f'Invalid replay shape or value in {key}')
                destination[:] = source
            if np.any(abs(buffer.arrays['action']) > 1):
                raise ValueError('Replay actions must lie in [-1, 1]')
            if np.any((buffer.arrays['done'] < 0) | (buffer.arrays['done'] > 1)):
                raise ValueError('Terminal indicators must lie in [0, 1]')
            buffer.size = size
            return buffer
