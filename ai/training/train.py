import argparse
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

from model import TinyBatteryNetwork


FEATURES = ["temperature_c", "voltage_v", "current_a", "soc_percent"]


def seed_everything(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def load_dataset(csv_path):
    frame = pd.read_csv(csv_path)
    frame = frame.loc[frame["data_quality"].eq("valid")].copy()
    frame = frame.dropna(subset=FEATURES)
    numeric = frame[FEATURES].apply(pd.to_numeric, errors="coerce")
    frame = frame.loc[numeric.notna().all(axis=1)]
    return frame


def split_sequences(frame, seed):
    sequence_ids = np.array(sorted(frame["sequence_id"].unique()), dtype=np.int64)
    rng = np.random.default_rng(seed)
    rng.shuffle(sequence_ids)
    train_count = int(len(sequence_ids) * 0.70)
    validation_count = int(len(sequence_ids) * 0.15)
    train_ids = sequence_ids[:train_count]
    validation_ids = sequence_ids[train_count:train_count + validation_count]
    test_ids = sequence_ids[train_count + validation_count:]
    return train_ids, validation_ids, test_ids


def make_tensor(frame, mean, scale):
    values = frame[FEATURES].to_numpy(dtype=np.float32)
    normalized = (values - mean) / scale
    labels = frame["label_id"].to_numpy(dtype=np.int64)
    return torch.from_numpy(normalized.copy()), torch.from_numpy(labels.copy())


def train(dataset_path, model_dir, seed=2026, epochs=40, learning_rate=0.01, batch_size=512):
    seed_everything(seed)
    frame = load_dataset(dataset_path)
    train_ids, validation_ids, test_ids = split_sequences(frame, seed)

    train_set = set(train_ids.tolist())
    validation_set = set(validation_ids.tolist())
    test_set = set(test_ids.tolist())
    if train_set & validation_set or train_set & test_set or validation_set & test_set:
        raise ValueError("Sequence contamination exists between splits.")

    train_frame = frame[frame["sequence_id"].isin(train_ids)]
    validation_frame = frame[frame["sequence_id"].isin(validation_ids)]
    mean = train_frame[FEATURES].to_numpy(dtype=np.float32).mean(axis=0)
    scale = train_frame[FEATURES].to_numpy(dtype=np.float32).std(axis=0)
    scale = np.where(scale < 1e-7, 1.0, scale)

    train_features, train_labels = make_tensor(train_frame, mean, scale)
    validation_features, validation_labels = make_tensor(validation_frame, mean, scale)

    model = TinyBatteryNetwork(input_size=4, hidden_size=8, output_size=4)
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    criterion = nn.CrossEntropyLoss()

    history = []
    best_validation_loss = float("inf")
    best_state = None
    overfit_detected = False

    for epoch in range(epochs):
        model.train()
        permutation = torch.randperm(len(train_features))
        training_loss = 0.0
        for start in range(0, len(train_features), batch_size):
            indices = permutation[start:start + batch_size]
            batch_features = train_features[indices]
            batch_labels = train_labels[indices]
            optimizer.zero_grad()
            logits = model(batch_features)
            loss = criterion(logits, batch_labels)
            loss.backward()
            optimizer.step()
            training_loss += loss.item() * len(indices)
        training_loss /= max(1, len(train_features))

        model.eval()
        with torch.no_grad():
            validation_logits = model(validation_features)
            validation_loss = criterion(validation_logits, validation_labels).item()

        history.append({
            "epoch": epoch + 1,
            "training_loss": training_loss,
            "validation_loss": validation_loss,
        })
        if validation_loss < best_validation_loss:
            best_validation_loss = validation_loss
            best_state = {name: value.detach().cpu().clone() for name, value in model.state_dict().items()}

    if len(history) >= 10:
        recent = history[-5:]
        earlier = history[-10:-5]
        if earlier and sum(item["validation_loss"] for item in recent) / len(recent) > sum(
            item["validation_loss"] for item in earlier
        ) / len(earlier):
            overfit_detected = True

    model_dir = Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    model.load_state_dict(best_state)
    torch.save(model.state_dict(), model_dir / "best_model.pt")

    with (model_dir / "training_history.json").open("w", encoding="utf-8") as file:
        json.dump(history, file, indent=2)
    with (model_dir / "normalization.json").open("w", encoding="utf-8") as file:
        json.dump({"mean": mean.tolist(), "scale": scale.tolist(), "features": FEATURES}, file, indent=2)
    with (model_dir / "class_mapping.json").open("w", encoding="utf-8") as file:
        json.dump({
            "0": "normal",
            "1": "anomaly",
            "2": "potential_overheating",
            "3": "potential_overcurrent",
        }, file, indent=2)
    with (model_dir / "training_config.json").open("w", encoding="utf-8") as file:
        json.dump({
            "seed": seed,
            "epochs": epochs,
            "learning_rate": learning_rate,
            "batch_size": batch_size,
            "architecture": "Linear(4,8)->ReLU->Linear(8,4)",
            "optimizer": "Adam",
            "loss": "CrossEntropyLoss",
            "train_sequences": len(train_ids),
            "validation_sequences": len(validation_ids),
            "test_sequences": len(test_ids),
            "best_validation_loss": best_validation_loss,
            "overfit_detected": overfit_detected,
        }, file, indent=2)

    result = {
        "train_sequences": len(train_ids),
        "validation_sequences": len(validation_ids),
        "test_sequences": len(test_ids),
        "best_validation_loss": best_validation_loss,
        "overfit_detected": overfit_detected,
        "model_path": str(model_dir / "best_model.pt"),
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="ai/dataset/generated/battery_sequences.csv")
    parser.add_argument("--model-dir", default="ai/models")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--learning-rate", type=float, default=0.01)
    parser.add_argument("--batch-size", type=int, default=512)
    arguments = parser.parse_args()
    print(json.dumps(train(
        arguments.dataset,
        arguments.model_dir,
        arguments.seed,
        arguments.epochs,
        arguments.learning_rate,
        arguments.batch_size,
    ), indent=2))
