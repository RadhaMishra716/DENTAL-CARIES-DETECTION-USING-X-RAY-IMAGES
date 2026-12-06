"""Modular Attention Residual U-Net for High-Resolution Dental Caries Segmentation.

Supports full 2x2 ablation matrix:
- M1: Attention Residual U-Net (use_attention=True, use_residual=True) [Proposed]
- M2: Residual U-Net           (use_attention=False, use_residual=True) [Ablation]
- M3: Attention U-Net          (use_attention=True, use_residual=False) [Ablation]
- M4: Standard U-Net           (use_attention=False, use_residual=False) [Baseline]
"""

from typing import Optional
import torch
import torch.nn as nn
import torch.nn.functional as F


class StandardDoubleConv(nn.Module):
    """Standard double convolution block: [Conv-BN-ReLU]*2 without residual shortcut."""

    def __init__(self, in_channels: int, out_channels: int, dropout_prob: float = 0.0):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Dropout2d(p=dropout_prob) if dropout_prob > 0 else nn.Identity(),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.conv(x)


class ResidualDoubleConv(nn.Module):
    """Residual double convolution block: [Conv-BN-ReLU]*2 + Residual Shortcut."""

    def __init__(self, in_channels: int, out_channels: int, dropout_prob: float = 0.0):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Dropout2d(p=dropout_prob) if dropout_prob > 0 else nn.Identity(),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        )

        if in_channels != out_channels:
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1, bias=False),
                nn.BatchNorm2d(out_channels),
            )
        else:
            self.shortcut = nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.conv(x) + self.shortcut(x)


class AttentionGate(nn.Module):
    """Additive Attention Gate (Oktay et al., 2018).
    
    Filters skip connection features (x) using gating signals (g) from coarser decoder layers.
    """

    def __init__(self, in_channels: int, gating_channels: int, inter_channels: Optional[int] = None):
        super().__init__()
        if inter_channels is None:
            inter_channels = max(1, in_channels // 2)

        self.W_g = nn.Sequential(
            nn.Conv2d(gating_channels, inter_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(inter_channels),
        )

        self.W_x = nn.Sequential(
            nn.Conv2d(in_channels, inter_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(inter_channels),
        )

        self.psi = nn.Sequential(
            nn.Conv2d(inter_channels, 1, kernel_size=1, bias=False),
            nn.BatchNorm2d(1),
            nn.Sigmoid(),
        )

        self.relu = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor, g: torch.Tensor) -> torch.Tensor:
        # Match spatial resolution if gating feature is at lower resolution
        if x.shape[2:] != g.shape[2:]:
            g = F.interpolate(g, size=x.shape[2:], mode="bilinear", align_corners=True)

        w_g = self.W_g(g)
        w_x = self.W_x(x)
        f = self.relu(w_g + w_x)
        alpha = self.psi(f)
        return x * alpha


class UpBlock(nn.Module):
    """Upsampling block with optional Attention Gate and configurable convolution block."""

    def __init__(
        self,
        in_channels: int,
        skip_channels: int,
        out_channels: int,
        use_attention: bool = True,
        use_residual: bool = True,
        dropout_prob: float = 0.0,
    ):
        super().__init__()
        self.up = nn.Upsample(scale_factor=2, mode="bilinear", align_corners=True)
        self.use_attention = use_attention
        if use_attention:
            self.attention = AttentionGate(in_channels=skip_channels, gating_channels=in_channels)

        block_cls = ResidualDoubleConv if use_residual else StandardDoubleConv
        self.conv = block_cls(in_channels + skip_channels, out_channels, dropout_prob=dropout_prob)

    def forward(self, x: torch.Tensor, skip: torch.Tensor) -> torch.Tensor:
        x_up = self.up(x)

        # Handle potential odd dimension rounding
        diff_y = skip.size()[2] - x_up.size()[2]
        diff_x = skip.size()[3] - x_up.size()[3]
        if diff_y != 0 or diff_x != 0:
            x_up = F.pad(x_up, [diff_x // 2, diff_x - diff_x // 2, diff_y // 2, diff_y - diff_y // 2])

        if self.use_attention:
            skip = self.attention(x=skip, g=x)

        cat = torch.cat([skip, x_up], dim=1)
        return self.conv(cat)


class UNet(nn.Module):
    """Configurable U-Net Architecture for Binary Dental Caries Segmentation.

    Args:
        in_channels: Number of input image channels (default 3 for RGB).
        out_channels: Number of segmentation output channels (default 1 for binary caries).
        base_channels: Base feature map count in initial conv (default 32).
        use_attention: Whether to use attention gates on skip connections (default True).
        use_residual: Whether to use residual shortcuts in conv blocks (default True).
        dropout_prob: Dropout probability in bottleneck layer (default 0.2).
    """

    def __init__(
        self,
        in_channels: int = 3,
        out_channels: int = 1,
        base_channels: int = 32,
        use_attention: bool = True,
        use_residual: bool = True,
        dropout_prob: float = 0.2,
    ):
        super().__init__()
        c = base_channels
        self.use_attention = use_attention
        self.use_residual = use_residual
        block_cls = ResidualDoubleConv if use_residual else StandardDoubleConv

        # Encoder (Contracting Path)
        self.inc = block_cls(in_channels, c)
        self.down1 = nn.Sequential(
            nn.MaxPool2d(2),
            block_cls(c, c * 2),
        )
        self.down2 = nn.Sequential(
            nn.MaxPool2d(2),
            block_cls(c * 2, c * 4),
        )
        self.down3 = nn.Sequential(
            nn.MaxPool2d(2),
            block_cls(c * 4, c * 8),
        )
        self.down4 = nn.Sequential(
            nn.MaxPool2d(2),
            block_cls(c * 8, c * 16, dropout_prob=dropout_prob),
        )

        # Decoder (Expanding Path)
        self.up1 = UpBlock(c * 16, c * 8, c * 8, use_attention=use_attention, use_residual=use_residual)
        self.up2 = UpBlock(c * 8, c * 4, c * 4, use_attention=use_attention, use_residual=use_residual)
        self.up3 = UpBlock(c * 4, c * 2, c * 2, use_attention=use_attention, use_residual=use_residual)
        self.up4 = UpBlock(c * 2, c, c, use_attention=use_attention, use_residual=use_residual)

        # 1x1 Final Convolution (Logits)
        self.outc = nn.Conv2d(c, out_channels, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Encoder
        x1 = self.inc(x)
        x2 = self.down1(x1)
        x3 = self.down2(x2)
        x4 = self.down3(x3)
        x5 = self.down4(x4)

        # Decoder with Skip Connections
        d = self.up1(x5, x4)
        d = self.up2(d, x3)
        d = self.up3(d, x2)
        d = self.up4(d, x1)

        logits = self.outc(d)
        return logits


def get_model(
    in_channels: int = 3,
    out_channels: int = 1,
    base_channels: int = 32,
    use_attention: bool = True,
    use_residual: bool = True,
) -> nn.Module:
    """Factory helper to instantiate the segmentation model."""
    return UNet(
        in_channels=in_channels,
        out_channels=out_channels,
        base_channels=base_channels,
        use_attention=use_attention,
        use_residual=use_residual,
    )
