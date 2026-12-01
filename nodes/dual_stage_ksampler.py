import comfy.samplers
import nodes


class DualStageKSampler:
    """
    轻量双阶段 K采样器：
    基于 ComfyUI 原生 KSampler 扩展，支持在指定步数无缝切换模型与正/负提示词。
    例如总步数 steps=6，stage2_start_step=4：
      - 第 0~4 步使用第一阶段 (model / positive / negative)
      - 第 4~6 步无缝衔接使用第二阶段 (model_stage2 / positive_stage2 / negative_stage2)
    第二阶段任一输入未连接时，自动沿用第一阶段对应输入。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("MODEL", {"tooltip": "第一阶段模型（例如已加载 LoRA 的模型）。"}),
                "positive": ("CONDITIONING", {"tooltip": "第一阶段正向提示词。"}),
                "negative": ("CONDITIONING", {"tooltip": "第一阶段负向提示词。"}),
                "latent_image": ("LATENT", {"tooltip": "输入的 Latent 图像。"}),
                "seed": (
                    "INT",
                    {
                        "default": 0,
                        "min": 0,
                        "max": 0xFFFFFFFFFFFFFFFF,
                        "control_after_generate": True,
                        "tooltip": "用于生成初始噪声的随机种子。",
                    },
                ),
                "steps": (
                    "INT",
                    {
                        "default": 6,
                        "min": 1,
                        "max": 10000,
                        "tooltip": "两阶段合计的总采样步数。",
                    },
                ),
                "cfg": (
                    "FLOAT",
                    {
                        "default": 1.0,
                        "min": 0.0,
                        "max": 100.0,
                        "step": 0.1,
                        "round": 0.01,
                        "tooltip": "无分类器引导系数 (CFG)。",
                    },
                ),
                "sampler_name": (
                    comfy.samplers.KSampler.SAMPLERS,
                    {"tooltip": "采样器算法。"},
                ),
                "scheduler": (
                    comfy.samplers.KSampler.SCHEDULERS,
                    {"tooltip": "噪声调度器。"},
                ),
                "denoise": (
                    "FLOAT",
                    {
                        "default": 1.0,
                        "min": 0.0,
                        "max": 1.0,
                        "step": 0.01,
                        "tooltip": "去噪强度。",
                    },
                ),
                "stage2_start_step": (
                    "INT",
                    {
                        "default": 4,
                        "min": 0,
                        "max": 10000,
                        "tooltip": "第二阶段开始的步数。例：总步数6、设为4，则0-4步走第一阶段，4-6步走第二阶段；设为0则全程第二阶段；≥总步数则全程第一阶段。",
                    },
                ),
            },
            "optional": {
                "model_stage2": (
                    "MODEL",
                    {"tooltip": "第二阶段模型（例如未加载 LoRA 或降低 LoRA 权重的模型；不连则沿用第一阶段 model）。"},
                ),
                "positive_stage2": (
                    "CONDITIONING",
                    {"tooltip": "第二阶段正向提示词（不连则沿用第一阶段 positive）。"},
                ),
                "negative_stage2": (
                    "CONDITIONING",
                    {"tooltip": "第二阶段负向提示词（不连则沿用第一阶段 negative）。"},
                ),
            },
        }

    RETURN_TYPES = ("LATENT",)
    OUTPUT_TOOLTIPS = ("双阶段采样完成后的 Latent。",)
    FUNCTION = "sample"

    CATEGORY = "model/sampling"
    DESCRIPTION = "轻量双阶段 K采样器：在指定步数无缝切换模型与提示词，保留原生采样器体验与预览。"
    SEARCH_ALIASES = ["sampler", "ksampler", "dual", "stage", "双阶段", "K采样器", "两阶段"]

    def sample(
        self,
        model,
        positive,
        negative,
        latent_image,
        seed,
        steps,
        cfg,
        sampler_name,
        scheduler,
        denoise=1.0,
        stage2_start_step=4,
        model_stage2=None,
        positive_stage2=None,
        negative_stage2=None,
    ):
        m2 = model_stage2 if model_stage2 is not None else model
        p2 = positive_stage2 if positive_stage2 is not None else positive
        n2 = negative_stage2 if negative_stage2 is not None else negative

        has_stage2_override = (
            model_stage2 is not None
            or positive_stage2 is not None
            or negative_stage2 is not None
        )

        # 未接入任何第二阶段输入，或第二阶段开始步数 >= 总步数 -> 全程仅跑第一阶段
        if not has_stage2_override or stage2_start_step >= steps:
            return nodes.common_ksampler(
                model,
                seed,
                steps,
                cfg,
                sampler_name,
                scheduler,
                positive,
                negative,
                latent_image,
                denoise=denoise,
            )

        # 第二阶段从第 0 步开始 -> 全程仅跑第二阶段
        if stage2_start_step <= 0:
            return nodes.common_ksampler(
                m2,
                seed,
                steps,
                cfg,
                sampler_name,
                scheduler,
                p2,
                n2,
                latent_image,
                denoise=denoise,
            )

        # 第一阶段：0 -> stage2_start_step，保留剩余噪声供第二阶段无缝衔接
        (stage1_latent,) = nodes.common_ksampler(
            model,
            seed,
            steps,
            cfg,
            sampler_name,
            scheduler,
            positive,
            negative,
            latent_image,
            denoise=denoise,
            disable_noise=False,
            start_step=0,
            last_step=stage2_start_step,
            force_full_denoise=False,
        )

        # 第二阶段：stage2_start_step -> steps，不再重复加噪，完成剩余去噪
        return nodes.common_ksampler(
            m2,
            seed,
            steps,
            cfg,
            sampler_name,
            scheduler,
            p2,
            n2,
            stage1_latent,
            denoise=denoise,
            disable_noise=True,
            start_step=stage2_start_step,
            last_step=steps,
            force_full_denoise=True,
        )


NODE_CLASS_MAPPINGS = {
    "DualStageKSampler": DualStageKSampler,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "DualStageKSampler": "K采样器 (双阶段)",
}
