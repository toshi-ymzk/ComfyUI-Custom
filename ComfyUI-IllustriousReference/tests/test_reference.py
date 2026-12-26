import unittest
from importlib import import_module
from unittest.mock import AsyncMock, Mock, patch

import torch

from comfy.model_base import SDXL
from comfy.model_patcher import ModelPatcher
from comfy.patcher_extension import WrapperExecutor, WrappersMP

extension = import_module("custom_nodes.ComfyUI-IllustriousReference")
node = extension.IllustriousReference


class MigrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_legacy_workflow(self):
        plugin = await extension.comfy_entrypoint()
        self.assertEqual(await plugin.get_node_list(), [node])
        with patch.object(extension, "ComfyAPI") as api:
            register = api.return_value.node_replacement.register = AsyncMock()
            await plugin.on_load()
        replacement, = register.await_args.args
        self.assertEqual(replacement.old_node_id, "ReinaReference")
        self.assertEqual(replacement.new_node_id, node.define_schema().node_id)
        self.assertEqual(replacement.old_widget_ids, ["gain", "start_at", "end_at", "layers", "noise_id"])
        self.assertEqual(replacement.input_mapping,
                         [{"old_id": i.id, "new_id": i.id} for i in node.define_schema().inputs])
        self.assertEqual(replacement.output_mapping, [{"old_idx": 0, "new_idx": 0}])


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.base = Mock(spec=SDXL)
        self.base.concat_keys = ()
        self.base.process_latent_in.side_effect = lambda x: x
        self.base.scale_latent_inpaint.side_effect = lambda t, noise, clean: clean + noise
        self.base.model_sampling = Mock()
        self.base.model_sampling.percent_to_sigma.side_effect = lambda p: 1 - p
        self.model = ModelPatcher(self.base, torch.device("cpu"), torch.device("cpu"), size=1)
        self.ref = {"samples": torch.zeros(2, 4, 8, 8)}

    def patch(self, gain=1., layers="all", start=0., end=1.):
        return node.execute(self.model, self.ref, gain, start, end, layers, 413)[0]

    def test_workflow_contract(self):
        schema = node.define_schema()
        self.assertEqual(schema.node_id, "IllustriousReference")
        self.assertEqual([i.id for i in schema.inputs],
                         ["model", "reference", "gain", "start_at", "end_at", "layers", "noise_id"])
        self.assertIs(self.patch(gain=0), self.model)
        with self.assertRaisesRegex(ValueError, "start_at"):
            self.patch(start=.8, end=.3)

    def test_model_isolation(self):
        state = torch.get_rng_state()
        self.model.set_model_unet_function_wrapper(str)
        patched = self.patch()
        self.assertTrue(torch.equal(state, torch.get_rng_state()))
        self.assertEqual(self.model.get_all_wrappers(WrappersMP.APPLY_MODEL), [])
        self.assertIs(patched.model_options["model_function_wrapper"], str)
        with self.assertRaisesRegex(ValueError, "one Illustrious"):
            node.execute(patched, self.ref, 1., 0., 1., "all", 413)

    def test_cfg_groups_and_schedule(self):
        patched = self.patch(start=.1, end=.8)
        wrappers = patched.get_all_wrappers(WrappersMP.APPLY_MODEL)
        share, = patched.model_options["transformer_options"]["patches"]["attn1_patch"]
        opts = {"cond_or_uncond": [1, 0], "block": ("output", 0), "block_index": 0}
        rows = torch.arange(4).reshape(4, 1, 1).float()
        calls = []

        def forward(x, sigma, concat, context, control, options, y):
            calls.append((len(x), context.flatten().tolist(), y.flatten().tolist(), control))
            return share(context, context, context + 5, options)

        executor = WrapperExecutor.new_class_executor(forward, self.base, wrappers)
        for sigma in (.95, .5, .1):
            calls.clear()
            q, k, v = executor.execute(rows, torch.full((4,), sigma), None, rows, "target", opts, y=rows + 1)
            self.assertEqual(calls[-1], (4, [0, 1, 2, 3], [1, 2, 3, 4], "target"))
            if sigma == .5:
                self.assertEqual(calls[0], (1, [2], [3], None))
                self.assertEqual(k[:, 1].tolist(), [[2]] * 4)
                self.assertEqual(v[:, 1].tolist(), [[7]] * 4)
            else:
                self.assertEqual(len(calls), 1)
                self.assertIs(k, q)
            self.assertNotIn("illustrious_reference", opts)

    def test_mixed_token_counts(self):
        target = torch.ones(4, 2, 4)
        ref = torch.full((1, 3, 4), 6.)
        opts = {"block": ("input", 0), "block_index": 0, "cond_or_uncond": [1, 0]}
        for mode in ("all", "positive", "soft", "detail", "output"):
            patch, = self.patch(.5, mode).model_options["transformer_options"]["patches"]["attn1_patch"]
            bank = {}
            patch(ref, ref, ref, dict(opts, illustrious_reference=(bank, True)))
            _, k, v = patch(target, target, target, dict(opts, illustrious_reference=(bank, False)))
            self.assertIs(k, v)
            self.assertEqual(bank, {})
            if mode in ("detail", "output"):
                self.assertIs(k, target)
            else:
                expected = {"positive": [1, 1, 1], "soft": [1, 3, 1], "all": [3, 3, 3]}
                self.assertEqual(k[:2, 2:, 0].tolist(), [expected[mode]] * 2)
                self.assertEqual(k[2:, 2:, 0].tolist(), [[3, 3, 3]] * 2)
