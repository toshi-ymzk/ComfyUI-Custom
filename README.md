# ComfyUI-Custom

ComfyUI のカスタムノードを個別にインストールできます。

| ノード | 用途 |
| --- | --- |
| [Illustrious Reference (SDXL)](ComfyUI-IllustriousReference/) | 参照画像の特徴を SDXL の生成に反映します。 |
| [Load Image-Text Dataset (Path)](ComfyUI-ImageTextDataset/) | 許可したフォルダから画像と同名のキャプションをペアで読み込みます。 |

## インストール

macOS / Linux では ComfyUI のルートで以下を実行します。必要なノードだけリンクし、ComfyUI を再起動してください。既に同名のフォルダがある場合は先に中身を確認してください。

```sh
git clone https://github.com/toshi-ymzk/ComfyUI-Custom.git ../ComfyUI-Custom
for node in ComfyUI-IllustriousReference ComfyUI-ImageTextDataset; do
    if [ ! -e "custom_nodes/$node" ] && [ ! -L "custom_nodes/$node" ]; then
        ln -s "../../ComfyUI-Custom/$node" "custom_nodes/$node"
    fi
done
```

データセット用ノードは初期状態で読み込みを拒否します。使う前に [許可フォルダ](ComfyUI-ImageTextDataset/#allowed-directories) を設定してください。共有サーバーではジョブを送信できる全員が許可フォルダの画像とテキストを読み取れます。

ノードの更新はこのリポジトリで `git pull --ff-only` を実行します。モデルやワークフローは同梱していません。

[本体フォークの変更点と更新手順](CUSTOMIZATIONS.md)
