import torch

from comfy.model_base import SDXL
from comfy.patcher_extension import WrappersMP
from comfy_api.latest import ComfyAPI, ComfyExtension, io


def _append_reference(original, tokens, gain, layers, labels):
    if gain != 1.0:
        tokens = tokens * gain
    shared = tokens.expand(original.shape[0], -1, -1)
    if layers in ("positive", "soft") and 1 in labels:
        # Keep the CFG groups rectangular even when reference and target sizes differ.
        own = original
        if tokens.shape[1] != original.shape[1]:
            indices = torch.arange(tokens.shape[1], device=original.device) * original.shape[1] // tokens.shape[1]
            own = original.index_select(1, indices)
        shared = shared.clone()
        stride = 2 if layers == "soft" else 1
        for flag, dest, src in zip(labels, shared.chunk(len(labels)), own.chunk(len(labels))):
            if flag:
                dest[:, ::stride] = src[:, ::stride]
    return torch.cat((original, shared), dim=1)


class IllustriousReference(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="IllustriousReference",
            display_name="Illustrious Reference (SDXL)",
            category="model_patches/SDXL",
            search_aliases=["SDXL Reference", "人物参照"],
            description="SDXLの自己注意に参照画像の特徴を加えます。服を変えるときは顔と髪を切り抜いてVAE Encodeへ。",
            inputs=[
                io.Model.Input("model"),
                io.Latent.Input("reference", tooltip="同じVAEでエンコードした参照画像。バッチの先頭1枚を使います。"),
                io.Float.Input("gain", default=1.0, min=0.0, max=2.0, step=0.01, tooltip="1で標準、0で参照を完全にオフ。"),
                io.Float.Input("start_at", default=0.0, min=0.0, max=1.0, step=0.01, tooltip="参照を開始する拡散スケジュール上の位置。"),
                io.Float.Input("end_at", default=1.0, min=0.0, max=1.0, step=0.01, tooltip="参照を終了する位置。1で最後まで。"),
                io.Combo.Input("layers", options=["all", "detail", "output", "positive", "soft"],
                               tooltip="allで全層、detailで640ch、outputで出力側。positiveとsoftは負の条件への参照を抑えます。"),
                io.Int.Input("noise_id", default=413, min=0, max=2147483647, tooltip="参照側専用のノイズシード。比較時は固定。"),
            ],
            outputs=[io.Model.Output()],
        )

    @classmethod
    def execute(cls, model, reference, gain, start_at, end_at, layers, noise_id):
        if not gain:
            return io.NodeOutput(model)
        if not isinstance(model.model, SDXL) or model.model.concat_keys:
            raise ValueError("Illustrious Reference requires a standard SDXL base checkpoint.")
        if start_at > end_at:
            raise ValueError("Illustrious Reference requires start_at <= end_at.")
        key = "illustrious_reference"
        if model.get_wrappers(WrappersMP.APPLY_MODEL, key):
            raise ValueError("Use one Illustrious Reference per model branch.")
        sampling = model.get_model_object("model_sampling")
        high = sampling.percent_to_sigma(start_at)
        low = sampling.percent_to_sigma(end_at)
        full_range = start_at == 0.0 and end_at == 1.0
        clean = model.model.process_latent_in(reference["samples"][:1])
        noise = torch.randn(clean.shape, generator=torch.Generator().manual_seed(noise_id))

        def share(q, k, v, opts):
            if key not in opts or (layers == "detail" and k.shape[-1] != 640):
                return q, k, v
            if layers == "output" and opts["block"][0] != "output":
                return q, k, v
            bank, recording = opts[key]
            block = (opts["block"], opts["block_index"])
            if recording:
                bank[block] = (k, v)
                return q, k, v
            rk, rv = bank.pop(block)
            labels = opts["cond_or_uncond"]
            keys = _append_reference(k, rk, gain, layers, labels)
            values = keys if k is v and rk is rv else _append_reference(v, rv, gain, layers, labels)
            return q, keys, values

        def predict(executor, x, sigma, c_concat, c_crossattn, control, transformer_options, **kwargs):
            opts = transformer_options
            if full_range or low <= sigma[0].item() <= high:
                labels = opts["cond_or_uncond"]
                group = labels.index(0) if 0 in labels else 0
                i = group * (x.shape[0] // len(labels))
                ref = executor.class_obj.scale_latent_inpaint(sigma[:1], noise.to(x), clean.to(x))
                # One bank per call. Target ControlNet residuals do not belong to the reference.
                bank = {}
                ref_opts = {**opts, key: (bank, True), "cond_or_uncond": [labels[group]]}
                executor(ref, sigma[:1], None, c_crossattn[i:i+1], None, ref_opts, y=kwargs["y"][i:i+1])
                opts = {**opts, key: (bank, False)}
            return executor(x, sigma, c_concat, c_crossattn, control, opts, **kwargs)

        patched = model.clone()
        patched.add_wrapper_with_key(WrappersMP.APPLY_MODEL, key, predict)
        patched.set_model_attn1_patch(share)
        return io.NodeOutput(patched)


class ReferenceExtension(ComfyExtension):
    async def on_load(self):
        widgets = ["gain", "start_at", "end_at", "layers", "noise_id"]
        await ComfyAPI().node_replacement.register(io.NodeReplace(
            old_node_id="ReinaReference",
            new_node_id="IllustriousReference",
            old_widget_ids=widgets,
            input_mapping=[{"old_id": name, "new_id": name} for name in ["model", "reference", *widgets]],
            output_mapping=[{"old_idx": 0, "new_idx": 0}],
        ))

    async def get_node_list(self):
        return [IllustriousReference]


async def comfy_entrypoint():
    return ReferenceExtension()
