import torch
from torch import nn

class TinyBatteryNetwork(nn.Module):
    def __init__(self, input_size=4, hidden_size=8, output_size=4):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, output_size),
        )

    def forward(self, features):
        return self.network(features)
