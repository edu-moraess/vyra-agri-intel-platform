import torch
from vyra_deeplabv3plus import DeepLabV3PlusResNet50, confusion_matrix, segmentation_metrics, BAND_ORDER, CLASS_NAMES

def run():
    torch.manual_seed(20261217)
    model = DeepLabV3PlusResNet50()
    x = torch.rand(2, 5, 64, 64)
    y = torch.randint(0, 6, (2, 64, 64))

    model.eval()
    with torch.no_grad():
        out_eval = model(x)
    assert tuple(out_eval.shape) == (2, 6, 64, 64)
    assert torch.isfinite(out_eval).all().item()

    model.train()
    model.zero_grad(set_to_none=True)
    logits = model(x)
    loss = torch.nn.functional.cross_entropy(logits, y)
    assert torch.isfinite(loss).item()
    loss.backward()
    grad_count = sum(p.grad is not None and torch.isfinite(p.grad).all().item()
                     for p in model.parameters())
    assert grad_count > 0

    cm = confusion_matrix(y, logits.detach().argmax(1), 6)
    assert tuple(cm.shape) == (6, 6) and cm.sum().item() == y.numel()
    return {
        "status": "MODEL_SMOKE_VALIDATED",
        "input_shape": list(x.shape), "output_shape": list(logits.shape),
        "loss_finite": bool(torch.isfinite(loss).item()),
        "finite_gradient_tensors": int(grad_count),
        "parameter_count": sum(p.numel() for p in model.parameters()),
        "band_order": list(BAND_ORDER), "class_names": list(CLASS_NAMES),
        "confusion_matrix_shape": list(cm.shape),
        "confusion_matrix_pixel_total": int(cm.sum().item()),
        "metrics_software_check": segmentation_metrics(cm),
        "synthetic_data_only": True, "dataset_loaded": False,
        "test_split_loaded": False, "training_executed": False,
    }

if __name__ == "__main__":
    print(run())
