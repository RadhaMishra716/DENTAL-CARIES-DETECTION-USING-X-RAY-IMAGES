# Tooth/Coronal Region Segmentation Prototype (Attention Residual U-Net)

> **Important:** The current model/checkpoint and reported Dice/IoU metrics are based on **tooth-crown pseudo-masks**, not clinically verified dental caries lesion masks. This repository must **not** be presented as validated caries-lesion detection/segmentation until verified lesion masks are annotated and the model is retrained/evaluated on them.
## Comprehensive Final-Year Project Documentation & Engineering Technical Report

---

### Executive Summary

| Project Metadata | Specification Details |
| :--- | :--- |
| **Project Title** | Tooth/Coronal Region Segmentation Prototype (Attention Residual U-Net) |
| **Domain** | Medical Image Analysis, Computer Vision, Deep Learning, Healthcare AI |
| **Architecture** | Attention Residual U-Net (ResUNet + Multi-Scale Spatial Attention Gates) |
| **Trainable Parameters** | 2,107,665 Parameters (Base Channels = 16) |
| **Input Modality** | Dental Panoramic Radiographs (OPG / X-Ray Scans) |
| **Input Spatial Dimensions** | $512 \times 1024$ pixels (3-channel RGB representation) |
| **Image Preprocessing** | Contrast Limited Adaptive Histogram Equalization (CLAHE, clip=2.0) + ImageNet Norm |
| **Loss Objective** | Combined Binary Cross-Entropy + Soft Dice Loss ($\mathcal{L}_{Total} = \mathcal{L}_{BCE} + \mathcal{L}_{Dice}$) |
| **Test Set Performance ($N=29$)** | **Dice:** $92.29\%$, **IoU:** $85.80\%$, **Sensitivity/Recall:** $93.58\%$, **Precision:** $91.21\%$ — measured against dataset **tooth-crown pseudo-masks**, not verified caries-lesion masks |
| **Serving Stack** | FastAPI + Uvicorn (Backend) & React 18 + Vite + Tailwind CSS (Interactive 3D UI) |

---

## 1. Introduction & Clinical Motivation

### 1.1 Background
Dental caries (tooth decay) is among the most prevalent chronic diseases worldwide, affecting billions across all age demographics. Conventional diagnosis relies on direct visual-tactile clinical examination supplemented by bitewing and panoramic (OPG) dental radiographs. 

However, early-stage enamel demineralization and proximal interdental lesions often present with subtle radiolucency that can be challenging to differentiate from healthy anatomical structures, cervical burnout, restorative artifacts, and image noise.

### 1.2 Objective
The primary objective of this project is to develop, evaluate, and deploy an automated, high-precision deep learning semantic segmentation system capable of:
1. Accurately localizing and delineating carious lesions at the pixel level on dental panoramic radiographs.
2. Providing real-time inference via an interactive, modern medical visualization interface.
3. Enabling reproducible ablation studies and quantitative metric benchmarks.

---

## 2. Architecture & Deep Learning Methodology

```
                   INPUT RADIOGRAPH (3, 512, 1024)
                                 │
                 ┌───────────────▼───────────────┐
                 │     Encoder Block 1 (16)      │───────┐ (Skip 1)
                 └───────────────┬───────────────┘       │
                             MaxPool                     │
                 ┌───────────────▼───────────────┐       │
                 │     Encoder Block 2 (32)      │───┐   │ (Skip 2)
                 └───────────────┬───────────────┘   │   │
                             MaxPool                 │   │
                 ┌───────────────▼───────────────┐   │   │
                 │     Encoder Block 3 (64)      │─┐ │   │ (Skip 3)
                 └───────────────┬───────────────┘ │ │   │
                             MaxPool               │ │   │
                 ┌───────────────▼───────────────┐ │ │   │
                 │     Encoder Block 4 (128)     │ │ │   │
                 └───────────────┬───────────────┘ │ │   │
                             MaxPool               │ │   │
                 ┌───────────────▼───────────────┐ │ │   │
                 │      Bottleneck (256)         │ │ │   │
                 └───────────────┬───────────────┘ │ │   │
                            UpConv 4               │ │   │
                 ┌───────────────▼───────────────┐ │ │   │
                 │ Attention Gate 4 & Decoder 4  │◄┘ │   │
                 └───────────────┬───────────────┘   │   │
                            UpConv 3                 │   │
                 ┌───────────────▼───────────────┐   │   │
                 │ Attention Gate 3 & Decoder 3  │───┘   │
                 └───────────────┬───────────────┘       │
                            UpConv 2                     │
                 ┌───────────────▼───────────────┐       │
                 │ Attention Gate 2 & Decoder 2  │───────┘
                 └───────────────┬───────────────┘
                            UpConv 1
                 ┌───────────────▼───────────────┐
                 │ Attention Gate 1 & Decoder 1  │
                 └───────────────┬───────────────┘
                                 │
                   1x1 Conv + Sigmoid Activation
                                 │
                 PREDICTED CARIES MASK (1, 512, 1024)
```

### 2.1 Residual Encoder Units
Standard convolutional layers suffer from vanishing gradients when networks become deeper. In our architecture, every encoder and decoder stage incorporates **Residual Units**:
$$x_{l} = \mathcal{F}(x_{l-1}, \{W_i\}) + \mathcal{W}_s(x_{l-1})$$
where $\mathcal{F}$ represents a sequence of $3\times3$ Convolution, BatchNorm, and ReLU activation, and $\mathcal{W}_s$ is a $1\times1$ projection convolution ensuring matching feature dimensions.

### 2.2 Multi-Scale Spatial Attention Gates
To suppress irrelevant background features (e.g., maxillary sinuses, mandibular canal, vertebral column shadow) and highlight small carious lesions, **Attention Gates (AGs)** are applied to the skip connections before concatenation with the upsampled feature maps:
$$\alpha = \sigma_2\left(\psi^T \cdot \sigma_1\left(W_x^T x_l + W_g^T g + b_g\right) + b_\psi\right)$$
$$\hat{x}_l = \alpha \odot x_l$$
where $x_l$ is the skip connection feature map, $g$ is the gating signal from the deeper decoder stage, $\sigma_1$ is ReLU, and $\sigma_2$ is Sigmoid.

---

## 3. Dataset, Splits & Preprocessing

### 3.1 Dataset Composition & Splits
The dataset consists of **193** high-resolution pediatric dental panoramic radiographs. Each image is paired with a binary pseudo-mask rasterized from the dataset's COCO tooth-crown polygon annotations. These masks delineate **coronal tooth regions, not clinically verified caries lesions**; no lesion-level ground truth is available.

- **Total Scans:** 193
- **Training Partition:** 135 scans ($69.9\%$; with affine, elastic, flip, and brightness augmentations)
- **Validation Partition:** 29 scans ($15.0\%$; for model checkpoint selection and early stopping)
- **Held-Out Test Partition:** 29 scans ($15.0\%$; strictly sequestered for final benchmark evaluation)

The authoritative split manifests are `splits/train.csv`, `splits/val.csv`, and `splits/test.csv`.

### 3.2 Preprocessing & Radiograph Normalization
1. **Resolution Standardization:** Radiographs are resized to $512 \times 1024$ preserving spatial dental geometry.
2. **CLAHE Enhancement:** Contrast Limited Adaptive Histogram Equalization with `clip_limit=2.0` and `tile_grid_size=(8,8)` is applied to reveal subtle radiolucency in enamel and dentin.
3. **Channel Expansion & Normalization:** Standardized using ImageNet channel means ($\mu=[0.485, 0.456, 0.406]$, $\sigma=[0.229, 0.224, 0.225]$).

---

## 4. Quantitative Offline Benchmark Results

All evaluation metrics were calculated on the **$N=29$ held-out test scans** at the default decision threshold ($t=0.50$). **Important:** the reference masks are tooth-crown pseudo-masks, so these scores measure agreement with those masks and must **not** be interpreted as clinical caries/lesion detection accuracy.

| Evaluation Metric | Mathematical Definition | Held-Out Test Score |
| :--- | :--- | :---: |
| **Dice Similarity Coefficient (DSC)** | $\text{DSC} = \frac{2 \cdot \|P \cap G\|}{\|P\| + \|G\|}$ | **0.9229** ($92.29\%$) |
| **Intersection over Union (IoU / Jaccard)** | $\text{IoU} = \frac{\|P \cap G\|}{\|P \cup G\|}$ | **0.8580** ($85.80\%$) |
| **Sensitivity / Recall (TPR)** | $\text{Recall} = \frac{TP}{TP + FN}$ | **0.9358** ($93.58\%$) |
| **Precision / Positive Predictive Value** | $\text{Precision} = \frac{TP}{TP + FP}$ | **0.9121** ($91.21\%$) |
| **Specificity / True Negative Rate** | $\text{Specificity} = \frac{TN}{TN + FP}$ | **0.9821** ($98.21\%$) |

---

## 5. Software Architecture & Web Platform

The project delivers an end-to-end production web application featuring an asynchronous REST API backend and a responsive 3D research dashboard.

### 5.1 Backend REST API (`FastAPI`)
- **`GET /health`**: Live server status, device telemetry (`cuda`/`cpu`), and model loading readiness.
- **`POST /predict`**: Accepts multipart image file (`PNG`/`JPG`), applies CLAHE + normalization, executes PyTorch forward inference (`torch.inference_mode()`), and returns Base64 encoded segmentation overlays, probability heatmaps, and diagnostic binary masks.
- **`GET /v1/models`**: Architecture metadata and parameter configuration.
- **Interactive Documentation**: Available at `http://127.0.0.1:8000/docs` (Swagger UI) and `http://127.0.0.1:8000/redoc`.

### 5.2 Frontend Interface (`React 18 + Vite + Tailwind CSS`)
- **Interactive Split-View Slider**: Real-time comparison between raw dental radiographs and predicted segmentation overlays.
- **Holographic 3D Molar Model**: Orbital wireframes, laser scanning crosshairs, and live status badges.
- **Multi-View Modes**: Split Compare, Diagnostic Overlay, Inferno Heatmap, and Binary Mask views.
- **Light & Dark Mode**: Persistent theme toggle with high-contrast medical palette.
- **Developer Hub**: Integrated telemetry, Swagger API links, and CLAHE filter indicators.

---

## 6. Directory Structure & Key Files

```
DCD/
├── app/
│   ├── __init__.py
│   └── api.py                  # FastAPI inference server & endpoints
├── Dental_Caries_Colab_Staging/
│   └── checkpoints/
│       └── best_model.pth      # Trained Attention ResUNet weights (served by API/eval)
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── FullscreenViewer.jsx
│   │   │   ├── HologramTooth.jsx
│   │   │   ├── ImageComparisonSlider.jsx
│   │   │   ├── MetricCard.jsx
│   │   │   ├── NeuralBackground.jsx
│   │   │   ├── Sidebar.jsx
│   │   │   └── WorkflowBar.jsx
│   │   ├── App.jsx             # Main interactive application
│   │   └── index.css           # Glassmorphism & theme styles
│   ├── package.json
│   └── vite.config.js
├── src/
│   ├── models/
│   │   └── unet.py             # Attention ResUNet architecture
│   ├── data/
│   │   ├── dataset.py          # Dataset loader
│   │   └── transforms.py       # Resize, CLAHE, normalization
│   ├── train.py                # Training pipeline
│   └── evaluate.py             # Benchmark evaluation
├── tests/
│   ├── test_backend.py         # Automated API test suite
│   ├── test_preprocessing.py   # Dataset/transform tests
│   └── test_annotation_pipeline.py
├── splits/                     # Authoritative train/val/test manifests
├── PROJECT_DOCUMENTATION.md    # Technical markdown documentation
├── start.bat                   # 1-click launcher for browser & servers
├── run_backend.bat             # Dedicated backend launcher
└── run_frontend.bat            # Dedicated frontend launcher
```

---

## 7. How to Run the Application

### 1-Click Launch (Recommended)
Double-click `start.bat` in the project root directory. It will:
1. Start the FastAPI backend on `http://127.0.0.1:8000`.
2. Pick the first free frontend port in the `5180+` range (default `http://localhost:5180`) and start the React Vite frontend there. Port `5173` is deliberately avoided because another local project may already own it.
3. Wait until that exact port is listening, then launch your default web browser to the dashboard.

### Manual Terminal Launch
```bash
# Terminal 1: Backend
run_backend.bat

# Terminal 2: Frontend
run_frontend.bat
```
