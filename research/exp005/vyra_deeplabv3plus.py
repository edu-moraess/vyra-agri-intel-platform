import torch
from torch import nn
from torch.nn import functional as F

BAND_ORDER = ("R", "G", "B", "NIR", "RE")
CLASS_NAMES = ("background", "maize", "amaranth", "barnyard_grass", "quickweed", "weed_other")


class ASPPConv(nn.Sequential):
    def __init__(self, in_channels, out_channels, dilation):
        super().__init__(
            nn.Conv2d(in_channels, out_channels, 3, padding=dilation, dilation=dilation, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        )


class ASPPPooling(nn.Module):
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.conv = nn.Conv2d(in_channels, out_channels, 1, bias=False)
        self.bn = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)

    def forward(self, x):
        size = x.shape[-2:]
        x = self.relu(self.bn(self.conv(self.pool(x))))
        return F.interpolate(x, size=size, mode="bilinear", align_corners=False)


class ASPP(nn.Module):
    def __init__(self, in_channels=2048, out_channels=256, rates=(6, 12, 18)):
        super().__init__()
        branches = [nn.Sequential(
            nn.Conv2d(in_channels, out_channels, 1, bias=False),
            nn.BatchNorm2d(out_channels), nn.ReLU(inplace=True)
        )]
        branches.extend(ASPPConv(in_channels, out_channels, rate) for rate in rates)
        branches.append(ASPPPooling(in_channels, out_channels))
        self.branches = nn.ModuleList(branches)
        self.project = nn.Sequential(
            nn.Conv2d(out_channels * len(branches), out_channels, 1, bias=False),
            nn.BatchNorm2d(out_channels), nn.ReLU(inplace=True), nn.Dropout(0.1)
        )

    def forward(self, x):
        return self.project(torch.cat([branch(x) for branch in self.branches], dim=1))


class DeepLabV3PlusResNet50(nn.Module):
    """Five-band, six-class DeepLabV3+ with ResNet-50 output stride 16."""
    def __init__(self, num_classes=6, in_channels=5):
        super().__init__()
        from torchvision.models import resnet50

        if in_channels != 5 or num_classes != 6:
            raise ValueError("EXP-005.3 requires exactly 5 input bands and 6 classes.")

        self.backbone = resnet50(
            weights=None,
            replace_stride_with_dilation=[False, False, True],
        )
        old = self.backbone.conv1
        self.backbone.conv1 = nn.Conv2d(
            5, old.out_channels, kernel_size=old.kernel_size,
            stride=old.stride, padding=old.padding, bias=False
        )
        nn.init.kaiming_normal_(self.backbone.conv1.weight, mode="fan_out", nonlinearity="relu")

        self.aspp = ASPP(2048, 256, (6, 12, 18))
        self.low_projection = nn.Sequential(
            nn.Conv2d(256, 48, 1, bias=False),
            nn.BatchNorm2d(48), nn.ReLU(inplace=True)
        )
        self.decoder = nn.Sequential(
            nn.Conv2d(304, 256, 3, padding=1, bias=False),
            nn.BatchNorm2d(256), nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, 3, padding=1, bias=False),
            nn.BatchNorm2d(256), nn.ReLU(inplace=True),
            nn.Conv2d(256, 6, 1)
        )

    def forward(self, x):
        if x.ndim != 4 or x.shape[1] != 5:
            raise ValueError("Expected input tensor [N, 5, H, W].")

        input_size = x.shape[-2:]
        b = self.backbone
        x = b.maxpool(b.relu(b.bn1(b.conv1(x))))
        low = b.layer1(x)
        x = b.layer2(low)
        x = b.layer3(x)
        high = b.layer4(x)

        high = self.aspp(high)
        high = F.interpolate(high, size=low.shape[-2:], mode="bilinear", align_corners=False)
        logits = self.decoder(torch.cat([high, self.low_projection(low)], dim=1))
        return F.interpolate(logits, size=input_size, mode="bilinear", align_corners=False)


def confusion_matrix(target, prediction, num_classes=6):
    target, prediction = target.reshape(-1).long(), prediction.reshape(-1).long()
    valid = ((target >= 0) & (target < num_classes) &
             (prediction >= 0) & (prediction < num_classes))
    encoded = num_classes * target[valid] + prediction[valid]
    return torch.bincount(encoded, minlength=num_classes**2).reshape(num_classes, num_classes)


def segmentation_metrics(matrix):
    matrix = matrix.to(torch.float64)
    tp, gt, pred = torch.diag(matrix), matrix.sum(1), matrix.sum(0)
    union = gt + pred - tp

    def ratio(a, b):
        values = torch.where(b > 0, a / b.clamp_min(1), torch.full_like(b, float("nan")))
        return [None if not torch.isfinite(v) else round(v.item(), 8) for v in values]

    iou = ratio(tp, union)
    present = [v for v in iou if v is not None]
    return {
        "iou_per_class": iou,
        "precision_per_class": ratio(tp, pred),
        "recall_per_class": ratio(tp, gt),
        "macro_miou_present_classes": round(sum(present) / len(present), 8) if present else None,
    }
