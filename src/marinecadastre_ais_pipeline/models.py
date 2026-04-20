from __future__ import annotations

import torch
from torch import nn


class SequenceRegressor(nn.Module):
    def __init__(self, model_name: str, input_size: int, hidden_size: int, num_layers: int) -> None:
        super().__init__()
        model_name = model_name.lower()
        self.model_name = model_name
        bidirectional = model_name == "bilstm"
        if model_name in {"lstm", "bilstm"}:
            self.rnn = nn.LSTM(
                input_size=input_size,
                hidden_size=hidden_size,
                num_layers=num_layers,
                batch_first=True,
                bidirectional=bidirectional,
            )
        elif model_name == "gru":
            self.rnn = nn.GRU(
                input_size=input_size,
                hidden_size=hidden_size,
                num_layers=num_layers,
                batch_first=True,
            )
        elif model_name == "rnn":
            self.rnn = nn.RNN(
                input_size=input_size,
                hidden_size=hidden_size,
                num_layers=num_layers,
                batch_first=True,
                nonlinearity="tanh",
            )
        else:
            raise ValueError(f"Unsupported model: {model_name}")
        output_size = hidden_size * (2 if bidirectional else 1)
        self.head = nn.Linear(output_size, input_size)

    def forward(self, inputs: torch.Tensor, hidden: torch.Tensor | tuple[torch.Tensor, torch.Tensor] | None = None):
        outputs, hidden = self.rnn(inputs, hidden)
        predictions = self.head(outputs)
        return predictions, hidden
