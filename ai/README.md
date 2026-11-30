# AI Milestone 1

Milestone 1 contains a synthetic 3S Li-ion battery dataset generator and a tiny PyTorch neural network training pipeline.

The implementation remains isolated under ai/. Existing STM32 firmware and tools/synthetic_ai_dataset.py are unchanged.

Build and run commands:

```bash
source .venv/bin/activate
python ai/training/generate_dataset.py
python ai/training/train.py --dataset ai/dataset/generated/battery_sequences.csv --model-dir ai/models --epochs 40
python ai/training/evaluate.py --dataset ai/dataset/generated/battery_sequences.csv --model-dir ai/models --output-dir ai/models
python -m unittest ai/tests/test_milestone1.py
```

Synthetic accuracy does not establish real-world battery performance or safety.

The initial 1,000-sequence dataset contains 180,000 records with 180 samples per sequence and seed 2026.

Latest synthetic evaluation: 90.35% accuracy and 0.927 macro F1. The model contains 76 parameters and the saved state dictionary is 2,811 bytes.

## Milestone 2

Run INT8 quantization and export:

```bash
source .venv/bin/activate
python ai/export/quantize_model.py
python -m unittest ai/tests/test_milestone2.py
```

The INT8 export is under ai/export/. The FP32 state dictionary remains the reference. Integer-path held-out accuracy is 89.10% with 95.75% FP32/INT8 agreement.

## Milestone 3 firmware integration

`AiModel::assess` calls the exported integer network through `lib/application/battery_model_int8.cpp`. Only conversion from the existing float-valued `SensorPacket` to scaled integer inputs uses floating-point operations; network layers and normalization are integer-only. Invalid or out-of-domain input maps to the advisory anomaly class.

Integration increased the PlatformIO Flash report by 628 bytes (29,204 to 29,832) with no reported static RAM increase (9,608 bytes). Cortex-M3 compiler stack reports 80 bytes for inference and 24 bytes for its direct caller. Actual task high-water margin and target execution time are not measured.
