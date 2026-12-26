# Illustrious Reference (SDXL)

SDXL の自己注意に、参照画像から取り出した特徴を加えます。参照専用の重みや人物 LoRA は不要です。動作確認は WAI-Illustrious v17 と Mac の MPS で行いました。

## 使い方

1. Load Image で参照画像を開き、Image Crop で頭頂から顎、横髪までを囲みます。服を替えるときは元の服の面積を減らします。
2. 例えば幅と高さが 7 対 9 の範囲なら 896 × 1152 に拡大し、VAE Encode の出力を本ノードの reference に接続します。縦横比が違う場合は拡大先のサイズも合わせます。
3. プロンプトに髪色・長さ・分け目・目の色・アクセサリー、服とポーズ、背景を指定します。まずは初期値で実行します。
4. 比較するときは KSampler の seed と文章を固定して、gain を 0 と 1 で切り替えます。顔だけでなく、髪型、服、ポーズ、背景の変化も見比べてください。

## 配線と設定

- チェックポイントの MODEL → Illustrious Reference → KSampler。LoRA を併用するときは適用後の MODEL を接続します。
- 参照画像 → 切り抜き → 拡大 → 同じモデルの VAE Encode → reference。生成側は Empty Latent Image から始められます。
- 1 本の MODEL 系統につき本ノードは 1 個です。参照バッチの先頭 1 枚を生成バッチ全体で共有します。通常の SDXL ベース用です。Refiner と追加の連結入力を必要とするモデルは対象外です。

| 設定 | 初期値 | 動作 |
| --- | --- | --- |
| gain | 1.0 | 参照側の Key と Value の倍率。0 でモデルへの適用を省略。上流の画像読込とエンコードは実行されます。 |
| start_at / end_at | 0 / 1 | 拡散スケジュール上で参照する区間。開始が終了より遅い設定は無効です。 |
| layers | all | all は全層、detail は 640 チャンネルの層、output は出力ブロックだけに適用します。 |
| noise_id | 413 | 参照用のノイズシード。生成側の seed とは独立です。 |

positive は負の条件側に自身の特徴を追加し、soft はその半分を参照に置き換えます。参照と生成でトークン数が異なるときは、負の条件側の特徴を参照の長さに合わせて選びます。

通常設定では各ステップに参照用の推論が 1 回加わります。同じ seed でも人物以外の構図が変わることがあります。顔認証や同一人物の保証は行いません。

## 互換性とテスト

ノード ID は `IllustriousReference`、検索名は `Illustrious Reference (SDXL)` です。旧 ID `ReinaReference` の警告が出たら、詳細の「Replace Node」で設定と配線を引き継げます。

ComfyUI ルートでモデルの重みを使わずにテストできます。

```sh
venv/bin/python -B -c 'from comfy.cli_args import args; args.cpu=True; import unittest; unittest.main(module=None)' discover -s custom_nodes/ComfyUI-IllustriousReference/tests -v
```
